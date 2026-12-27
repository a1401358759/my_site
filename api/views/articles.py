from datetime import datetime

from django.shortcuts import get_object_or_404

from api.forms import BlogListForm
from api.selectors import (
    build_article_queryset,
    get_related_articles,
    paginate_articles,
)
from api.serializers import (
    serialize_article_detail,
    serialize_article_list_item,
    serialize_nav_article,
)
from article.constants import BlogStatus, EditorKind
from article.models import Article
from article.sanitize import clean_html
from utils.errorcode import ERRORCODE
from utils.response import http_response


def blog_list(request):
    form = BlogListForm(request.GET)
    form.is_valid()

    title = (form.cleaned_data.get("title") or "").strip()
    page_num = form.cleaned_data.get("page_num") or 1
    page_size = form.cleaned_data.get("page_size") or 10

    blogs, total, total_pages = paginate_articles(
        build_article_queryset(keyword=title), page_num, page_size
    )
    blog_list = []
    for blog in blogs:
        blog_list.append(
            {
                "blog_id": blog.id,
                "title": blog.title,
                "author": blog.author.name,
                "classification": blog.classification.name,
                "content": blog.content
                if blog.editor == EditorKind.Markdown
                else clean_html(blog.content),
                "publish_time": blog.publish_time.strftime("%Y-%m-%d"),
                "count": blog.count,
            }
        )

    return http_response(
        request,
        statuscode=ERRORCODE.SUCCESS,
        context={
            "blog_list": blog_list,
            "total": total,
            "total_pages": total_pages,
            "page_num": page_num,
            "page_size": page_size,
        },
    )


def article_detail(request, article_id):
    article = get_object_or_404(
        Article.objects.select_related("author", "classification").prefetch_related("tags"),
        id=article_id,
        status=BlogStatus.PUBLISHED,
    )

    previous_article = article.get_before_article()
    next_article = article.get_after_article()
    related_articles = get_related_articles(article)

    return http_response(
        request,
        statuscode=ERRORCODE.SUCCESS,
        context={
            "article": serialize_article_detail(article),
            "previous_article": serialize_nav_article(previous_article),
            "next_article": serialize_nav_article(next_article),
            "related_articles": [serialize_article_list_item(item) for item in related_articles],
            "not_update_days": (datetime.now() - article.last_update).days,
        },
    )
