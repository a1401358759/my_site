# -*- coding: utf-8 -*-

from datetime import datetime
import re
from django.db.models import Q
from django.db.models import Count, Sum
from django.db.models.functions import Length, Substr, TruncMonth
from django.shortcuts import get_object_or_404
from django.utils.html import strip_tags
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt

from utils.errorcode import ERRORCODE
from utils.common import form_error
from utils.dlibs.http.response import http_response
from utils.dlibs.tools.paginator import paginate
from article.models import (
    Article, CarouselImg, Classification, Tag, Links, OwnerMessage
)
from article.constants import BlogStatus, CarouselImgType, EditorKind
from django.core.cache import cache
from article.backends import cache_get, get_archieve
from article.comments import cached_comment_page, submit_comment
from article.forms import CommentForm, GetCommentsForm
from article.sanitize import clean_html
from .forms import (
    BlogListForm, HomeFeedForm
)


def _plain_text_without_code(content, editor):
    content = content or ''
    if editor == EditorKind.RichText:
        html = clean_html(content)
        html = re.sub(r'<(pre|code|script|style)\b[^>]*>.*?</\1>', ' ', html, flags=re.S | re.I)
        return " ".join(strip_tags(html).split())

    text = re.sub(r'```.*?(```|$)', ' ', content, flags=re.S)
    text = re.sub(r'~~~.*?(~~~|$)', ' ', text, flags=re.S)
    text = re.sub(r'`[^`]*`', ' ', text)
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', text)
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'^\s{0,3}#{1,6}\s*', '', text, flags=re.M)
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.M)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.M)
    text = re.sub(r'[>*_~#]', ' ', text)
    return " ".join(text.split())


def _estimate_read_minutes(content, editor):
    content = content or ''
    code_lines = 0
    if editor == EditorKind.RichText:
        html = clean_html(content)
        text = re.sub(r'<(pre|code)\b[^>]*>.*?</\1>', ' ', html, flags=re.S | re.I)
        chars = len(re.sub(r'\s+', '', strip_tags(text)))
    else:
        blocks = re.findall(r'```.*?(?:```|$)', content, flags=re.S)
        for block in blocks:
            lines = [line for line in block.splitlines()[1:] if line.strip() and line.strip() != '```']
            code_lines += len(lines)
        text = re.sub(r'```.*?(```|$)', ' ', content, flags=re.S)
        text = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', text)
        text = re.sub(r'[#*>`\-\[\]()!]', '', text)
        chars = len(re.sub(r'\s+', '', text))
    return max(1, round(chars / 400 + code_lines / 40))


def _serialize_article_list_item(article):
    content = getattr(article, 'excerpt', None)
    if content is None:
        content = article.content or ""
    summary = _plain_text_without_code(content, article.editor)
    if len(summary) > 110:
        summary = summary[:110].rstrip() + '…'
    read_minutes = getattr(article, 'read_minutes', None)
    if read_minutes is None:
        content_chars = getattr(article, 'content_chars', None)
        if content_chars is None:
            read_minutes = _estimate_read_minutes(getattr(article, 'content', '') or '', article.editor)
        else:
            read_minutes = max(1, round(content_chars / 400))
    return {
        "blog_id": article.id,
        "title": article.title,
        "author": article.author.name,
        "classification": article.classification.name,
        "classification_id": article.classification_id,
        "tags": [item.name for item in article.tags.all()],
        "summary": summary,
        "editor": article.editor,
        "publish_time": article.publish_time.strftime('%Y-%m-%d'),
        "last_update": article.last_update.strftime('%Y-%m-%d %H:%M'),
        "count": article.count,
        "read_minutes": read_minutes,
    }


def _serialize_article_detail(article):
    return {
        "blog_id": article.id,
        "title": article.title,
        "author": {
            "name": article.author.name,
            "email": article.author.email,
            "website": article.author.website,
        },
        "classification": {
            "id": article.classification_id,
            "name": article.classification.name,
        },
        "tags": [{"id": item.id, "name": item.name} for item in article.tags.all()],
        "content": article.content if article.editor == EditorKind.Markdown else clean_html(article.content),
        "publish_time": article.publish_time.strftime('%Y-%m-%d %H:%M'),
        "last_update": article.last_update.strftime('%Y-%m-%d %H:%M'),
        "count": article.count,
        "editor": article.editor,
        "status": article.status,
        "read_minutes": _estimate_read_minutes(article.content, article.editor),
    }


def _serialize_nav_article(article):
    if not article:
        return None
    return {
        "blog_id": article.id,
        "title": article.title,
        "publish_time": article.publish_time.strftime('%Y-%m-%d')
    }


def _build_article_queryset(keyword="", tag="", classification="", year=None, month=None, excerpt_only=False):
    query = Q(status=BlogStatus.PUBLISHED)
    if keyword:
        query &= (
            Q(title__icontains=keyword) |
            Q(classification__name__icontains=keyword) |
            Q(tags__name__icontains=keyword)
        )
    if tag:
        query &= Q(tags__name=tag)
    if classification:
        query &= Q(classification__name=classification)
    if year:
        query &= Q(publish_time__year=year)
    if month:
        query &= Q(publish_time__month=month)
    queryset = Article.objects.select_related('author', 'classification').prefetch_related('tags').filter(query)
    queryset = queryset.annotate(content_chars=Length('content'))
    if excerpt_only:
        queryset = queryset.defer('content').annotate(excerpt=Substr('content', 1, 800))
    return queryset.distinct().order_by('-publish_time')


def _paginate_articles(article_queryset, page_num, page_size):
    blogs, total = paginate(article_queryset, page_num, page_size, page_list=False)
    if total == 0:
        return [], 0, 0
    return list(blogs.object_list), total, blogs.paginator.num_pages


def blog_list(request):
    form = BlogListForm(request.GET)
    form.is_valid()

    title = (form.cleaned_data.get("title") or "").strip()
    page_num = form.cleaned_data.get('page_num') or 1
    page_size = form.cleaned_data.get('page_size') or 10

    blogs, total, total_pages = _paginate_articles(_build_article_queryset(keyword=title), page_num, page_size)
    blog_list = []
    for blog in blogs:
        blog_list.append({
            "blog_id": blog.id,
            "title": blog.title,
            "author": blog.author.name,
            "classification": blog.classification.name,
            "content": blog.content if blog.editor == EditorKind.Markdown else clean_html(blog.content),
            "publish_time": blog.publish_time.strftime('%Y-%m-%d'),
            "count": blog.count
        })

    return http_response(request, statuscode=ERRORCODE.SUCCESS, context={
        "blog_list": blog_list,
        "total": total,
        "total_pages": total_pages,
        "page_num": page_num,
        "page_size": page_size,
    })


def get_banners(request):
    banners = CarouselImg.objects.filter(img_type=CarouselImgType.BANNER).order_by('-weights', 'id')
    banner_list = []
    for item in banners:
        banner_list.append({
            "img_url": item.path,
            "link_url": item.link,
            "name": item.name,
            "description": item.description,
        })

    context = {
        "banner_list": banner_list
    }
    return http_response(request, statuscode=ERRORCODE.SUCCESS, context=context)


def home_feed(request):
    form = HomeFeedForm(request.GET)
    form.is_valid()
    keyword = (form.cleaned_data.get('keyword') or '').strip()
    tag = (form.cleaned_data.get('tag') or '').strip()
    classification = (form.cleaned_data.get('classification') or '').strip()
    year = form.cleaned_data.get('year')
    month = form.cleaned_data.get('month')
    page_num = form.cleaned_data.get('page_num') or 1
    page_size = form.cleaned_data.get('page_size') or 8

    article_queryset = _build_article_queryset(
        keyword=keyword,
        tag=tag,
        classification=classification,
        year=year,
        month=month,
        excerpt_only=True,
    )
    article_list, total, total_pages = _paginate_articles(article_queryset, page_num, page_size)

    meta = _home_feed_meta()

    return http_response(request, statuscode=ERRORCODE.SUCCESS, context={
        "filters": {
            "keyword": keyword,
            "tag": tag,
            "classification": classification,
            "year": year,
            "month": month,
        },
        "articles": [_serialize_article_list_item(item) for item in article_list],
        "popular_articles": meta['popular_articles'],
        "classification_list": meta['classification_list'],
        "tag_list": meta['tag_list'],
        "archive_list": meta['archive_list'],
        "banner_list": meta['banner_list'],
        "ads_list": meta['ads_list'],
        "link_list": meta['link_list'],
        "site_stats": meta['site_stats'],
        "total": total,
        "total_pages": total_pages,
        "page_num": page_num,
        "page_size": page_size,
    })


def _home_feed_meta():
    cached = cache_get('tmp_home_feed_meta')
    if isinstance(cached, dict):
        return cached
    popular_articles = Article.objects.select_related('author', 'classification').prefetch_related('tags').filter(
        status=BlogStatus.PUBLISHED
    ).defer('content').annotate(
        excerpt=Substr('content', 1, 800), content_chars=Length('content')
    ).order_by('-count', '-publish_time')[:6]
    classification_list = list(Classification.objects.annotate(
        article_count=Count('article', filter=Q(article__status=BlogStatus.PUBLISHED), distinct=True)
    ).values('id', 'name', 'article_count').order_by('-article_count', 'id'))
    tag_list = list(Tag.objects.annotate(
        article_count=Count('article', filter=Q(article__status=BlogStatus.PUBLISHED), distinct=True)
    ).filter(article_count__gt=0).values('id', 'name', 'article_count').order_by('-article_count', 'id'))
    archive_rows = Article.objects.filter(status=BlogStatus.PUBLISHED).annotate(
        month=TruncMonth('publish_time')
    ).values('month').annotate(article_count=Count('id')).order_by('-month')
    archive_list = []
    for item in archive_rows:
        archive_month = item['month']
        archive_list.append({
            'year': archive_month.year,
            'month': archive_month.month,
            'label': archive_month.strftime('%Y-%m'),
            'article_count': item['article_count'],
        })
    site_stats = Article.objects.filter(status=BlogStatus.PUBLISHED).aggregate(
        article_count=Count('id'),
        read_count=Sum('count'),
    )
    site_stats['read_count'] = site_stats.get('read_count') or 0
    meta = {
        'popular_articles': [_serialize_article_list_item(item) for item in popular_articles],
        'classification_list': classification_list,
        'tag_list': tag_list,
        'archive_list': archive_list,
        'banner_list': list(CarouselImg.objects.filter(img_type=CarouselImgType.BANNER).order_by('-weights', 'id').values(
            'id', 'name', 'description', 'path', 'link', 'weights'
        )),
        'ads_list': list(CarouselImg.objects.filter(img_type=CarouselImgType.ADS).order_by('-weights', 'id').values(
            'id', 'name', 'description', 'path', 'link', 'weights'
        )),
        'link_list': list(Links.objects.order_by('-weights', 'id').values(
            'id', 'name', 'link', 'avatar', 'desc', 'email', 'weights'
        )),
        'site_stats': site_stats,
    }
    cache.set('tmp_home_feed_meta', meta, 3600)
    return meta


def archive_timeline(request):
    archive_data = get_archieve('tmp_archive')
    timeline = []
    for month_date, month_articles in archive_data.items():
        timeline.append({
            "year": month_date.year,
            "month": month_date.month,
            "label": month_date.strftime('%Y-%m'),
            "article_count": len(month_articles),
            "articles": [{
                "blog_id": item.id,
                "title": item.title,
                "publish_time": item.publish_time.strftime('%Y-%m-%d %H:%M'),
                "publish_day": item.publish_time.strftime('%m.%d'),
                "count": item.count,
            } for item in month_articles],
        })
    return http_response(request, statuscode=ERRORCODE.SUCCESS, context={
        "archive_timeline": timeline,
    })


def _comment_origin_allowed(request):
    origin = request.headers.get('Origin')
    if not origin:
        return True
    allowed = set(settings.CORS_ALLOWED_ORIGINS)
    allowed.add(f'{request.scheme}://{request.get_host()}')
    return origin in allowed


@csrf_exempt
def comments_v1(request):
    # 新前端跨域提交 JSON，读不到本站 CSRF cookie。评论不依赖登录态，但只接受本站和已允许的前端来源。
    if request.method == 'GET':
        form = GetCommentsForm(request.GET)
        if not form.is_valid():
            return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)

        page_num = form.cleaned_data.get('page_num') or 1
        page_size = form.cleaned_data.get('page_size') or 10
        target = form.cleaned_data.get('target')
        comment_list, total = cached_comment_page(target, page_num, page_size, include_location=True)

        return http_response(request, statuscode=ERRORCODE.SUCCESS, context={
            "comment_list": comment_list,
            "total": total,
            "page_num": page_num,
            "page_size": page_size,
        })

    if request.method == 'POST':
        if not _comment_origin_allowed(request):
            return http_response(request, statuscode=ERRORCODE.FAILED, msg_cn='请求来源不被允许')
        form_data = request.POST if request.POST else request.parameters
        form = CommentForm(form_data)
        if not form.is_valid():
            return http_response(request, statuscode=ERRORCODE.PARAM_ERROR, msg_cn='</br>'.join(form_error(form)))

        statuscode, msg_cn = submit_comment(request, form.cleaned_data)
        if msg_cn:
            return http_response(request, statuscode=statuscode, msg_cn=msg_cn)
        return http_response(request, statuscode=statuscode)

    return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)



def message_feed(request):
    import random
    messages = list(OwnerMessage.objects.all())
    if not messages:
        return http_response(request, statuscode=ERRORCODE.SUCCESS, context={'owner_message': None})
    item = random.choice(messages)
    return http_response(request, statuscode=ERRORCODE.SUCCESS, context={
        'owner_message': {
            'id': item.id,
            'summary': item.summary or '',
            'message': item.message or '',
            'editor': item.editor,
            'last_update': item.last_update.strftime('%Y-%m-%d %H:%M'),
        }
    })


def _get_related_articles(article, limit=4):
    tag_ids = {tag.id for tag in article.tags.all()}
    candidate_filter = Q(classification_id=article.classification_id)
    if tag_ids:
        candidate_filter |= Q(tags__id__in=tag_ids)

    base_queryset = Article.objects.filter(
        status=BlogStatus.PUBLISHED
    ).select_related('author', 'classification').prefetch_related('tags').defer(
        'content'
    ).annotate(excerpt=Substr('content', 1, 800))

    candidates = base_queryset.filter(candidate_filter).exclude(id=article.id).distinct()

    def relevance_key(item):
        item_tag_ids = {tag.id for tag in item.tags.all()}
        shared_tags = len(item_tag_ids & tag_ids)
        same_classification = 1 if item.classification_id == article.classification_id else 0
        score = shared_tags * 3 + same_classification
        return (score, shared_tags, same_classification, item.publish_time, item.count or 0)

    ranked = sorted(candidates, key=relevance_key, reverse=True)
    selected = ranked[:limit]
    if len(selected) < limit:
        excluded_ids = [article.id] + [item.id for item in selected]
        fallback = base_queryset.exclude(id__in=excluded_ids).order_by('-publish_time')[:limit - len(selected)]
        selected.extend(list(fallback))
    return selected


def article_detail(request, article_id):
    article = get_object_or_404(
        Article.objects.select_related('author', 'classification').prefetch_related('tags'),
        id=article_id,
        status=BlogStatus.PUBLISHED
    )

    previous_article = article.get_before_article()
    next_article = article.get_after_article()
    related_articles = _get_related_articles(article)

    return http_response(request, statuscode=ERRORCODE.SUCCESS, context={
        "article": _serialize_article_detail(article),
        "previous_article": _serialize_nav_article(previous_article),
        "next_article": _serialize_nav_article(next_article),
        "related_articles": [_serialize_article_list_item(item) for item in related_articles],
        "not_update_days": (datetime.now() - article.last_update).days,
    })
