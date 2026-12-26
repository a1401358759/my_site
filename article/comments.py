# -*- coding: utf-8 -*-

import hashlib
import random
import string
from datetime import datetime

from django.core.cache import cache

import markdown

from article.backends import cache_get, clear_cache, gravatar_url
from article.sanitize import clean_html
from article.models import Comments, Visitor
from article.tasks import send_email_task
from config.common_conf import BLOGGER_EMAIL, DOMAIN_NAME
from utils.dlibs.tools.tools import get_clientip
from utils.errorcode import ERRORCODE
from utils.libs.utils.lbs import get_location_by_ip
from utils.send_email import MailTemplate, render_mail


def _send_email(mail, mail_body):
    try:
        send_email_task.delay(mail, mail_body)
    except Exception:
        return


def serialize_comments(comments, include_location=False):
    md = markdown.Markdown(extensions=[
        'markdown.extensions.extra',
        'markdown.extensions.codehilite',
        'markdown.extensions.toc',
    ])
    comment_list = []
    for item in comments:
        email = (item.user.email or '').strip().lower()
        nickname = (item.user.nickname or '').strip()
        avatar_seed = f'{email}|{nickname}' if email else nickname
        avatar_hash = hashlib.md5(avatar_seed.encode('utf-8')).hexdigest() if avatar_seed else ''
        row = {
            'comment_id': item.id,
            'anchor': item.anchor,
            'comment': clean_html(md.convert(item.content)),
            'avatar': item.user.avatar,
            'avatar_hash': avatar_hash,
            'website': item.user.website,
            'nickname': item.user.nickname,
            'blogger': True if item.user.blogger else False,
            'created_time': item.created_time.strftime('%Y-%m-%d %H:%M'),
            'reply_to': True if item.reply_to else False,
            'reply_to_user': item.reply_to.nickname if item.reply_to else '',
            'parent_id': item.parent_id,
            'parent_anchor': item.parent.anchor if item.parent else '',
            'parent_comment': clean_html(md.convert(item.parent.content)) if item.parent else '',
        }
        if include_location:
            row.update({
                'country': item.country,
                'province': item.province,
                'city': item.city,
            })
        comment_list.append(row)
    return comment_list


def cached_comment_page(target, page_num, page_size, include_location=False):
    """评论渲染结果按页面缓存，提交新评论时随 target 一起失效。"""
    from utils.dlibs.tools.paginator import paginate

    key = f"tmp_comment_html:{'1' if include_location else '0'}:{target}"
    cached = cache_get(key)
    if not isinstance(cached, list):
        comments = Comments.objects.filter(target=target).select_related(
            'user', 'reply_to', 'parent'
        ).order_by('-id')
        cached = serialize_comments(comments, include_location=include_location)
        cache.set(key, cached, 3600)
    page, total = paginate(cached, page_num, page_size, page_list=False)
    return list(page.object_list) if total else [], total


def submit_comment(request, cleaned_data):
    """保存评论。成功返回 (SUCCESS, None)，失败返回 (错误码, 中文说明)。"""
    nickname = cleaned_data.get('nickname')
    email = cleaned_data.get('email')
    website = cleaned_data.get('website')
    content = cleaned_data.get('content')
    target = cleaned_data.get('target')
    parent_comment_id = cleaned_data.get('parent_comment_id')

    try:
        ip_address = get_clientip(request)
        rate_key = f'comment-rate:{ip_address}'
        if cache.get(rate_key):
            return ERRORCODE.FAILED, '您刚提交过评论，请稍后再提交！'

        user, _ = Visitor.objects.update_or_create(
            nickname=nickname,
            email=email,
            defaults={
                'nickname': nickname,
                'email': email,
                'website': website,
                'avatar': gravatar_url(email),
            },
        )
        country, province, city = get_location_by_ip(ip_address)
        anchor = ''.join(random.sample(string.ascii_lowercase + string.digits, 16))
        comment_data = {
            'user_id': user.id,
            'content': content,
            'target': target,
            'ip_address': ip_address,
            'country': country,
            'province': province,
            'city': city,
            'anchor': anchor,
        }

        if parent_comment_id:
            parent_comment = Comments.objects.select_related('user').filter(pk=parent_comment_id).first()
            if not parent_comment:
                return ERRORCODE.PARAM_ERROR, '回复的评论不存在'
            reply_to = parent_comment.user
            comment_data.update({'parent_id': parent_comment_id, 'reply_to': reply_to})
            if reply_to.email:
                mail_body = render_mail(
                    MailTemplate.notify_parent_user,
                    parent_user=reply_to.nickname,
                    parent_comment=parent_comment.content,
                    comment_user=nickname,
                    comment=content,
                    target_url=DOMAIN_NAME + parent_comment.target,
                    anchor='#' + parent_comment.anchor,
                )
                _send_email(reply_to.email, mail_body)

        Comments.objects.create(**comment_data)
        clear_cache(target, f'tmp_comment_html:0:{target}', f'tmp_comment_html:1:{target}')
        if not parent_comment_id and not user.blogger:
            mail_body = render_mail(
                MailTemplate.notify_blogger,
                nickname=nickname,
                comment=content,
                target_url=DOMAIN_NAME + target,
                anchor='#' + anchor,
            )
            _send_email(BLOGGER_EMAIL, mail_body)
        cache.set(rate_key, str(datetime.now()), 60)
        return ERRORCODE.SUCCESS, None
    except Exception:
        return ERRORCODE.FAILED, '评论提交失败'
