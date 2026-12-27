import hashlib
import random
import re
import string
import time
from datetime import datetime, timedelta

import markdown
from django.conf import settings
from django.core.cache import cache
from loguru import logger

from article.backends import cache_get, clear_cache, gravatar_url
from article.constants import CommentStatus
from article.models import Comments, Visitor
from article.sanitize import clean_html
from article.tasks import send_email_task
from config.common_conf import BLOGGER_EMAIL, DOMAIN_NAME
from utils.dlibs.tools.tools import get_clientip
from utils.errorcode import ERRORCODE
from utils.libs.utils.lbs import get_location_by_ip
from utils.send_email import MailTemplate, render_mail


def _site_url():
    return settings.SITE_URL.rstrip("/")


def _send_email(mail, mail_body, subject=None):
    if not mail:
        return False
    try:
        send_email_task.delay(mail, mail_body, subject=subject)
        return True
    except Exception:
        logger.exception("提交邮件发送任务失败 receiver={} subject={}", mail, subject)
        return False


def send_reply_notification(parent_comment, nickname, content):
    if not parent_comment or not parent_comment.user.email:
        return False
    mail_body = render_mail(
        MailTemplate.notify_parent_user,
        parent_user=parent_comment.user.nickname,
        parent_comment=parent_comment.content,
        comment_user=nickname,
        comment=content,
        target_url=_site_url() + (parent_comment.target or ""),
        anchor="#" + (parent_comment.anchor or ""),
        site_url=_site_url(),
    )
    return _send_email(parent_comment.user.email, mail_body)


def send_blogger_notification(nickname, content, target, anchor):
    mail_body = render_mail(
        MailTemplate.notify_blogger,
        nickname=nickname,
        comment=content,
        target_url=_site_url() + (target or ""),
        anchor="#" + (anchor or ""),
        site_url=_site_url(),
    )
    return _send_email(BLOGGER_EMAIL, mail_body)


def send_pending_notification(comment, reason):
    target_url = _site_url() + (comment.target or "")
    review_url = DOMAIN_NAME.rstrip("/") + "/manager/comment-list/?status=1"
    mail_body = render_mail(
        MailTemplate.notify_pending_comment,
        nickname=comment.user.nickname,
        comment=comment.content,
        reason=reason,
        target_url=target_url,
        review_url=review_url,
        site_url=_site_url(),
    )
    return _send_email(
        BLOGGER_EMAIL, mail_body, subject="📝「杨学峰博客」有新的评论待审核"
    )


def _email_domain_blocked(email):
    domain = (email or "").strip().lower().rsplit("@", 1)[-1]
    if not domain:
        return False
    blocked = [
        item.lower() for item in getattr(settings, "COMMENT_BLOCKED_EMAIL_DOMAINS", [])
    ]
    return any(domain == item or domain.endswith("." + item) for item in blocked)


def _comment_review_reason(content, nickname, website):
    text = f"{nickname or ''}\n{website or ''}\n{content or ''}".lower()
    keywords = getattr(settings, "COMMENT_SPAM_KEYWORDS", [])
    for keyword in keywords:
        if keyword.lower() in text:
            return f"命中敏感词「{keyword}」"
    link_count = len(re.findall(r"https?://|www\.", content or "", flags=re.I))
    max_links = getattr(settings, "COMMENT_MAX_LINKS", 2)
    if link_count > max_links:
        return f"评论包含 {link_count} 个链接（上限 {max_links}）"
    return ""


def _check_form_timing(cleaned_data):
    opened_at = cleaned_data.get("form_opened_at")
    if not opened_at:
        return "评论表单已过期，请刷新页面后重试"
    elapsed_ms = int(time.time() * 1000) - int(opened_at)
    min_ms = getattr(settings, "COMMENT_MIN_FILL_SECONDS", 2) * 1000
    max_ms = getattr(settings, "COMMENT_MAX_AGE_SECONDS", 24 * 60 * 60) * 1000
    if elapsed_ms < min_ms:
        return "评论提交过快，请稍后再试"
    if elapsed_ms > max_ms:
        return "评论表单已过期，请刷新页面后重试"
    return None


def serialize_comments(comments, include_location=False):
    md = markdown.Markdown(
        extensions=[
            "markdown.extensions.extra",
            "markdown.extensions.codehilite",
            "markdown.extensions.toc",
        ]
    )
    comment_list = []
    for item in comments:
        email = (item.user.email or "").strip().lower()
        nickname = (item.user.nickname or "").strip()
        avatar_seed = f"{email}|{nickname}" if email else nickname
        avatar_hash = (
            hashlib.md5(avatar_seed.encode("utf-8")).hexdigest() if avatar_seed else ""
        )
        row = {
            "comment_id": item.id,
            "anchor": item.anchor,
            "comment": clean_html(md.convert(item.content)),
            "avatar": item.user.avatar,
            "avatar_hash": avatar_hash,
            "website": item.user.website,
            "nickname": item.user.nickname,
            "blogger": True if item.user.blogger else False,
            "created_time": item.created_time.strftime("%Y-%m-%d %H:%M"),
            "reply_to": True if item.reply_to else False,
            "reply_to_user": item.reply_to.nickname if item.reply_to else "",
            "parent_id": item.parent_id,
            "parent_anchor": item.parent.anchor if item.parent else "",
            "parent_comment": clean_html(md.convert(item.parent.content))
            if item.parent
            else "",
        }
        if include_location:
            row.update(
                {
                    "country": item.country,
                    "province": item.province,
                    "city": item.city,
                }
            )
        comment_list.append(row)
    return comment_list


def cached_comment_page(target, page_num, page_size, include_location=False):
    """评论渲染结果按页面缓存，提交新评论时随 target 一起失效。"""
    from utils.dlibs.tools.paginator import paginate

    key = f"tmp_comment_html:{'1' if include_location else '0'}:{target}"
    cached = cache_get(key)
    if not isinstance(cached, list):
        comments = (
            Comments.objects.filter(target=target, status=CommentStatus.APPROVED)
            .select_related("user", "reply_to", "parent")
            .order_by("-id")
        )
        cached = serialize_comments(comments, include_location=include_location)
        cache.set(key, cached, 3600)
    page, total = paginate(cached, page_num, page_size, page_list=False)
    return list(page.object_list) if total else [], total


def submit_comment(request, cleaned_data):
    """保存评论。成功返回 (SUCCESS, None 或提示语)，失败返回 (错误码, 中文说明)。"""
    nickname = cleaned_data.get("nickname")
    email = cleaned_data.get("email")
    website = cleaned_data.get("website")
    content = cleaned_data.get("content")
    target = cleaned_data.get("target")
    parent_comment_id = cleaned_data.get("parent_comment_id")

    # 蜜罐字段被填写时静默丢弃，避免机器人探测规则
    if (cleaned_data.get("contact_confirm") or "").strip():
        return ERRORCODE.SUCCESS, None

    timing_error = _check_form_timing(cleaned_data)
    if timing_error:
        return ERRORCODE.FAILED, timing_error

    try:
        ip_address = get_clientip(request)
        rate_key = f"comment-rate:{ip_address}"
        if cache.get(rate_key):
            return ERRORCODE.FAILED, "您刚提交过评论，请稍后再提交！"

        if _email_domain_blocked(email):
            return ERRORCODE.FAILED, "请使用常用邮箱地址"

        duplicate_window = getattr(settings, "COMMENT_DUPLICATE_WINDOW_MINUTES", 10)
        duplicate_since = datetime.now() - timedelta(minutes=duplicate_window)
        if Comments.objects.filter(
            target=target,
            content=content,
            user__email__iexact=email,
            created_time__gte=duplicate_since,
        ).exists():
            return ERRORCODE.FAILED, "请勿重复提交相同评论"

        parent_comment = None
        if parent_comment_id:
            parent_comment = (
                Comments.objects.select_related("user")
                .filter(pk=parent_comment_id, status=CommentStatus.APPROVED)
                .first()
            )
            if not parent_comment:
                return ERRORCODE.PARAM_ERROR, "回复的评论不存在"

        review_reason = _comment_review_reason(content, nickname, website)
        status = CommentStatus.PENDING if review_reason else CommentStatus.APPROVED

        user, _ = Visitor.objects.update_or_create(
            nickname=nickname,
            email=email,
            defaults={
                "nickname": nickname,
                "email": email,
                "website": website,
                "avatar": gravatar_url(email),
            },
        )
        country, province, city = get_location_by_ip(ip_address)
        anchor = "".join(random.sample(string.ascii_lowercase + string.digits, 16))
        comment_data = {
            "user": user,
            "content": content,
            "target": target,
            "ip_address": ip_address,
            "country": country,
            "province": province,
            "city": city,
            "anchor": anchor,
            "status": status,
        }

        if parent_comment:
            comment_data.update(
                {"parent_id": parent_comment.id, "reply_to": parent_comment.user}
            )

        comment = Comments.objects.create(**comment_data)
        cache.set(rate_key, str(datetime.now()), 60)

        if status == CommentStatus.PENDING:
            send_pending_notification(comment, review_reason)
            return ERRORCODE.SUCCESS, "评论已提交，审核通过后显示"

        clear_cache(
            target, f"tmp_comment_html:0:{target}", f"tmp_comment_html:1:{target}"
        )

        if parent_comment:
            send_reply_notification(parent_comment, nickname, content)
        elif not user.blogger:
            send_blogger_notification(nickname, content, target, anchor)
        return ERRORCODE.SUCCESS, None
    except Exception:
        return ERRORCODE.FAILED, "评论提交失败"
