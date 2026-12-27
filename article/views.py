import random
from xml.sax.saxutils import escape as xml_escape
from datetime import datetime
from django.core.cache import cache
from django.db.models import F, Q
from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_exempt
from utils.dlibs.tools.paginator import paginate
from utils.dlibs.http.response import render_json, http_response
from utils.dlibs.tools.tools import get_clientip
from utils.libs.utils.mine_qiniu import upload_data
from utils.errorcode import ERRORCODE
from utils.common import form_error
from article.models import Article, Classification, Comments, OwnerMessage, Tag
from article.constants import BlogStatus, CarouselImgType, CommentStatus
from django.db.models.functions import Substr
from article.backends import (
    get_tags_and_musics,
    get_popular_top10_blogs,
    get_links,
    get_classifications,
    get_date_list,
    get_archieve,
    get_carousel_imgs,
    get_site_stats,
    get_rendered_article,
)
from article.comments import cached_comment_page, submit_comment
from article.forms import CommentForm, GetCommentsForm


def sidebar_context():
    tag_list, music_list = get_tags_and_musics("tmp_tags", "tmp_musics")
    return {
        "new_post": get_popular_top10_blogs("tmp_new_post"),
        "classification": get_classifications("tmp_classification"),
        "tag_list": tag_list,
        "music_list": music_list,
        "date_list": get_date_list("tmp_date_list"),
        "ads_imgs": get_carousel_imgs("tmp_ads_imgs", CarouselImgType.ADS),
    }


@login_required
@csrf_exempt
@require_POST
def upload_file(request):
    """
    editor.md上传图片接口
    """
    filestream = request.FILES.get("editormd-image-file")
    if not filestream:
        return render_json({"success": 0, "message": "请选择文件", "url": ""})
    if _upload_too_large(filestream):
        return render_json({"success": 0, "message": "文件不能大于 5MB", "url": ""})

    _, img_path = upload_data(filestream, "blog")
    return render_json({"success": 1, "message": "上传成功", "url": img_path})


@login_required
@csrf_exempt
@require_POST
def upload_rich_file(request):
    """
    wangEditor上传图片接口, 支持批量上传
    """
    files = request.FILES
    if not files:
        return render_json({"errno": 1, "data": []})

    img_path_list = []
    for item in files:
        filestream = files.get(item)
        if _upload_too_large(filestream):
            return render_json({"errno": 1, "data": []})
        _, img_path = upload_data(filestream, "blog")
        img_path_list.append(img_path)

    return render_json({"errno": 0, "data": img_path_list})


MAX_UPLOAD_SIZE = 5 * 1024 * 1024
LIST_EXCERPT_LENGTH = 800


def _upload_too_large(filestream):
    return filestream.size > MAX_UPLOAD_SIZE


def _published_articles():
    return (
        Article.objects.filter(status=BlogStatus.PUBLISHED)
        .select_related("author", "classification")
        .prefetch_related("tags")
        .defer("content")
        .annotate(excerpt=Substr("content", 1, LIST_EXCERPT_LENGTH))
        .order_by("-publish_time")
    )


def _render_article_list(request, articles, **flags):
    page_num = request.GET.get("page") or 1
    page_size = request.GET.get("page_size") or 5
    articles, total = paginate(articles, page_num=page_num, page_size=page_size)
    context = {
        "articles": articles,
        "total": total,
        "page_num": page_num,
        "page_size": page_size,
    }
    context.update(flags)
    if flags.get("is_search"):
        context["error"] = total == 0
    context.update(sidebar_context())
    return render(request, "blog/index.html", context)


def home(request):
    """
    博客首页
    """
    carouse_imgs = get_carousel_imgs(
        "tmp_carouse_imgs", CarouselImgType.BANNER
    )  # 轮播图
    return _render_article_list(
        request, _published_articles(), is_home=True, carouse_imgs=carouse_imgs
    )


def detail(request, year, month, day, id):
    """
    博客详情
    """
    try:
        article = (
            Article.objects.select_related("author", "classification")
            .prefetch_related("tags")
            .defer("content")
            .get(id=id, status=BlogStatus.PUBLISHED)
        )
        # 文章阅读量统计，12小时内连续访问的IP只记录一次
        ip_address = get_clientip(request)
        key = ip_address + "_" + str(id)
        if cache.add(key, "1", 12 * 60 * 60):
            Article.objects.filter(pk=article.pk).update(count=F("count") + 1)
            article.count += 1

        statics_count = get_site_stats()
        article.content, toc = get_rendered_article(article)
        before_article = article.get_before_article()
        after_article = article.get_after_article()
        not_update_days = (
            datetime.now() - article.last_update
        ).days  # 计算文章距现在多长时间没有更新
        context = locals()
        context.update(sidebar_context())
        return render(request, "blog/content.html", context)
    except Article.DoesNotExist:
        raise Http404


def archive_month(request, year, month):
    articles = _published_articles().filter(
        publish_time__year=year, publish_time__month=month
    )
    return _render_article_list(
        request, articles, is_arch_month=True, year=year, month=month
    )


def classfiDetail(request, classfi):
    """
    按分类查找
    """
    articles = Article.objects.none()
    temp = Classification.objects.filter(name__icontains=classfi).first()
    if temp:
        articles = _published_articles().filter(classification=temp)
    return _render_article_list(request, articles, is_classfi=True, classfi=classfi)


def tagDetail(request, tag):
    articles = Article.objects.none()
    temp = Tag.objects.filter(name=tag).first()
    if temp:
        articles = _published_articles().filter(tags=temp)
    return _render_article_list(request, articles, is_tag=True, tag=tag)


def about(request):
    """
    关于我
    """
    comments = (
        Comments.objects.filter(target=request.path, status=CommentStatus.APPROVED)
        .select_related("user", "reply_to", "parent")
        .order_by("-id")
    )
    page_num = request.GET.get("page") or 1
    comments, total = paginate(comments, page_num=page_num)
    context = locals()
    context.update(sidebar_context())
    return render(request, "blog/about.html", context)


def archive(request):
    """
    文章归档
    """
    archive = get_archieve("tmp_archive")
    context = locals()
    context.update(sidebar_context())
    return render(request, "blog/archive.html", context)


def blog_search(request):
    """
    实现对文章标题，标签，分类的搜索
    """
    query = Q()
    s = request.GET.get("s") or ""
    if s:
        query &= Q(title__icontains=s) | Q(classification__name=s) | Q(tags__name=s)

    articles = _published_articles().filter(query).distinct()
    return _render_article_list(request, articles, is_search=True, s=s)


def message(request):
    """
    主人寄语
    """
    own_messages = OwnerMessage.objects.all()
    own_message = (
        random.sample(list(own_messages), 1)[0] if own_messages else ""
    )  # 随机返回一个主人寄语
    context = locals()
    context.update(sidebar_context())
    return render(request, "blog/message.html", context)


@require_POST
def love(request):
    from django.contrib.auth import authenticate

    ip_address = get_clientip(request)
    rate_key = f"love-rate:{ip_address}"
    attempts = cache.get(rate_key) or 0
    if attempts >= 5:
        return render(request, "blog/404.html", status=404)

    name = request.POST.get("name")
    pw = request.POST.get("pw")
    user = authenticate(username=name, password=pw)
    if not user:
        cache.set(rate_key, attempts + 1, 15 * 60)
        return render(request, "blog/404.html", status=404)
    cache.delete(rate_key)
    return render(request, "blog/love.html")


@require_GET
def my_resume(request):
    return render(request, "resume/my_resume.html")


def links(request):
    """
    友情链接
    """
    links = get_links("tmp_links")
    random.shuffle(links)  # 友情链接随机排序
    context = locals()
    context.update(sidebar_context())
    return render(request, "blog/links.html", context)


def add_comments_view(request):
    """
    添加评论
    """
    form = CommentForm(request.POST)
    if not form.is_valid():
        return http_response(
            request,
            statuscode=ERRORCODE.PARAM_ERROR,
            msg_cn="</br>".join(form_error(form)),
        )

    statuscode, msg_cn = submit_comment(request, form.cleaned_data)
    if msg_cn:
        return http_response(request, statuscode=statuscode, msg_cn=msg_cn)
    return http_response(request, statuscode=statuscode)


def get_comments_view(request):
    """
    获取评论列表
    """
    form = GetCommentsForm(request.GET)
    if not form.is_valid():
        return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)

    page_num = form.cleaned_data.get("page_num") or 1
    page_size = form.cleaned_data.get("page_size") or 10
    target = form.cleaned_data.get("target")

    comment_list, total = cached_comment_page(target, page_num, page_size)

    return http_response(
        request,
        statuscode=ERRORCODE.SUCCESS,
        context={
            "comment_list": comment_list,
            "total": total,
            "page_num": page_num,
            "page_size": page_size,
        },
    )


@require_GET
def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /manager/",
        "Disallow: /api/",
        "",
        f"Sitemap: {settings.SITE_URL}/sitemap.xml",
    ]
    return HttpResponse(
        "\n".join(lines) + "\n", content_type="text/plain; charset=utf-8"
    )


@require_GET
def sitemap_xml(request):
    site_url = settings.SITE_URL.rstrip("/")
    latest_article = (
        Article.objects.filter(status=BlogStatus.PUBLISHED)
        .order_by("-last_update")
        .only("last_update")
        .first()
    )
    latest_date = (
        latest_article.last_update.date().isoformat() if latest_article else ""
    )

    static_pages = [
        ("/", "daily", "1.0"),
        ("/archive", "weekly", "0.8"),
        ("/message", "monthly", "0.5"),
        ("/links", "monthly", "0.5"),
        ("/about", "monthly", "0.5"),
    ]

    urls = []
    for path, changefreq, priority in static_pages:
        lastmod = latest_date if path == "/" and latest_date else ""
        urls.append((f"{site_url}{path}", lastmod, changefreq, priority))

    articles = (
        Article.objects.filter(status=BlogStatus.PUBLISHED)
        .only("id", "last_update")
        .order_by("-publish_time")
    )
    for article in articles:
        urls.append(
            (
                f"{site_url}/articles/{article.id}",
                article.last_update.date().isoformat(),
                "monthly",
                "0.7",
            )
        )

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for loc, lastmod, changefreq, priority in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{xml_escape(loc)}</loc>")
        if lastmod:
            lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append(f"    <changefreq>{changefreq}</changefreq>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return HttpResponse(
        "\n".join(lines) + "\n", content_type="application/xml; charset=utf-8"
    )


def page_not_found(request, exception):
    return render(request, "blog/404.html", status=404)
