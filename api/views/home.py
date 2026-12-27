from api.forms import HomeFeedForm
from api.selectors import (
    build_article_queryset,
    classification_list_data,
    link_list_data,
    paginate_articles,
    popular_articles,
    site_stats_data,
    tag_list_data,
)
from api.serializers import serialize_article_list_item
from article.caches import get_archieve
from article.constants import CarouselImgType
from article.models import CarouselImg, OwnerMessage
from utils.errorcode import ERRORCODE
from utils.paginator import normalize_page_size
from utils.response import http_response


def get_banners(request):
    banners = CarouselImg.objects.filter(img_type=CarouselImgType.BANNER).order_by("-weights", "id")
    banner_list = []
    for item in banners:
        banner_list.append(
            {
                "img_url": item.path,
                "link_url": item.link,
                "name": item.name,
                "description": item.description,
            }
        )

    context = {"banner_list": banner_list}
    return http_response(request, statuscode=ERRORCODE.SUCCESS, context=context)


def home_feed(request):
    form = HomeFeedForm(request.GET)
    form.is_valid()
    keyword = (form.cleaned_data.get("keyword") or "").strip()
    tag = (form.cleaned_data.get("tag") or "").strip()
    classification = (form.cleaned_data.get("classification") or "").strip()
    year = form.cleaned_data.get("year")
    month = form.cleaned_data.get("month")
    page_num = form.cleaned_data.get("page_num") or 1
    page_size = form.cleaned_data.get("page_size") or 8

    article_queryset = build_article_queryset(
        keyword=keyword,
        tag=tag,
        classification=classification,
        year=year,
        month=month,
        excerpt_only=True,
        include_tags=False,
    )

    has_filters = any([keyword, tag, classification, year, month])
    if has_filters:
        article_list, total, total_pages = paginate_articles(article_queryset, page_num, page_size)
        site_stats = site_stats_data()
    else:
        site_stats = site_stats_data()
        total = site_stats["article_count"]
        page_size = normalize_page_size(page_size, 8)
        total_pages = (total + page_size - 1) // page_size if total else 0
        if total_pages and page_num > total_pages:
            page_num = total_pages
        if page_num < 1:
            page_num = 1
        offset = (page_num - 1) * page_size
        article_list = list(article_queryset[offset : offset + page_size])

    return http_response(
        request,
        statuscode=ERRORCODE.SUCCESS,
        context={
            "filters": {
                "keyword": keyword,
                "tag": tag,
                "classification": classification,
                "year": year,
                "month": month,
            },
            "articles": [
                serialize_article_list_item(item, include_tags=False) for item in article_list
            ],
            "popular_articles": popular_articles(),
            "classification_list": classification_list_data(),
            "site_stats": site_stats,
            "total": total,
            "total_pages": total_pages,
            "page_num": page_num,
            "page_size": page_size,
        },
    )


def meta_feed(request):
    return http_response(
        request,
        statuscode=ERRORCODE.SUCCESS,
        context={
            "popular_articles": popular_articles(),
            "classification_list": classification_list_data(),
            "tag_list": tag_list_data(),
            "link_list": link_list_data(),
            "site_stats": site_stats_data(),
        },
    )


def archive_timeline(request):
    archive_data = get_archieve("tmp_archive")
    timeline = []
    for month_date, month_articles in archive_data.items():
        timeline.append(
            {
                "year": month_date.year,
                "month": month_date.month,
                "label": month_date.strftime("%Y-%m"),
                "article_count": len(month_articles),
                "articles": [
                    {
                        "blog_id": item.id,
                        "title": item.title,
                        "publish_time": item.publish_time.strftime("%Y-%m-%d %H:%M"),
                        "publish_day": item.publish_time.strftime("%m.%d"),
                        "count": item.count,
                    }
                    for item in month_articles
                ],
            }
        )
    return http_response(
        request,
        statuscode=ERRORCODE.SUCCESS,
        context={
            "archive_timeline": timeline,
        },
    )


def message_feed(request):
    import random

    messages = list(OwnerMessage.objects.all())
    if not messages:
        return http_response(request, statuscode=ERRORCODE.SUCCESS, context={"owner_message": None})
    item = random.choice(messages)
    return http_response(
        request,
        statuscode=ERRORCODE.SUCCESS,
        context={
            "owner_message": {
                "id": item.id,
                "summary": item.summary or "",
                "message": item.message or "",
                "editor": item.editor,
                "last_update": item.last_update.strftime("%Y-%m-%d %H:%M"),
            }
        },
    )
