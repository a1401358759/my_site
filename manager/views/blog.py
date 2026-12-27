from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from article.caches import clear_article_caches
from article.constants import BlogStatus, EditorKind
from article.models import Article, Author, Classification, Tag
from manager.forms import (
    OperateBlogForm,
    SearchBlogForm,
    UpdateBlogStatusForm,
)
from utils.common import form_error
from utils.errorcode import ERRORCODE
from utils.paginator import paginate
from utils.response import http_response


@login_required
def blog_list_view(request):
    """
    博客列表
    :param request:
    :return:
    """
    form = SearchBlogForm(request.GET)
    form.is_valid()
    query = Q()
    title = form.cleaned_data.get("title")
    if title:
        query &= Q(title__icontains=title) | Q(classification__name=title) | Q(tags__name=title)

    blogs = (
        Article.objects.select_related("classification")
        .prefetch_related("tags")
        .filter(query)
        .order_by("-id")
    )
    blog_list, total = paginate(blogs, request.GET.get("page") or 1)

    return render(
        request,
        "manager/blog_list.html",
        {
            "active_classes": [".blog", ".blog_list"],
            "params": request.GET,
            "form": form,
            "data_list": blog_list,
            "total": total,
        },
    )


@login_required
def blog_create_view(request):
    """
    博客添加
    """
    tp = "manager/create_blog.html"
    auhtors = Author.objects.values("id", "name")
    classifications = Classification.objects.values("id", "name")
    tags = Tag.objects.values("id", "name")
    context = {
        "active_classes": [".blog", ".blog_list"],
        "auhtors": auhtors,
        "classifications": classifications,
        "tags": tags,
        "blog_status": BlogStatus.CHOICES,
    }
    if request.method == "GET":
        return render(request, tp, context)

    if request.method == "POST":
        form = OperateBlogForm(request.POST)
        if not form.is_valid():
            messages.warning(request, "</br>".join(form_error(form)))
            return HttpResponseRedirect(reverse("blog_list"))
        try:
            article = Article.objects.create(
                title=form.cleaned_data.get("title"),
                author_id=form.cleaned_data.get("author"),
                classification_id=form.cleaned_data.get("classification"),
                content=form.cleaned_data.get("content"),
                count=form.cleaned_data.get("count"),
                status=form.cleaned_data.get("status"),
                editor=EditorKind.Markdown,
            )
            tags = request.POST.getlist("tags")
            article.set_tags(tags)
            messages.success(request, "添加成功")
            clear_article_caches()
            return HttpResponseRedirect(reverse("blog_list"))
        except Exception as ex:
            messages.warning(request, ex)
            return HttpResponseRedirect(reverse("blog_list"))


@login_required
def blog_edit_view(request, item_id):
    """
    博客编辑
    :param request:
    :return:
    """
    article = Article.objects.filter(id=item_id).first()
    if not article:
        messages.warning(request, "此博客不存在")
        return HttpResponseRedirect(reverse("blog_list"))

    selected_tags = article.get_tags()
    auhtors = Author.objects.values("id", "name")
    classifications = Classification.objects.values("id", "name")
    tags = Tag.objects.values("id", "name")
    context = {
        "active_classes": [".blog", ".blog_list"],
        "article": article,
        "auhtors": auhtors,
        "classifications": classifications,
        "tags": tags,
        "selected_tags": selected_tags,
        "blog_status": BlogStatus.CHOICES,
        "item_id": item_id,
    }
    if request.method == "GET":
        return render(request, "manager/edit_blog.html", context)

    if request.method == "POST":
        form = OperateBlogForm(request.POST)
        if not form.is_valid():
            messages.warning(request, "</br>".join(form_error(form)))
            return HttpResponseRedirect(reverse("blog_list"))

        try:
            new_tags = request.POST.getlist("tags")
            article.set_tags(new_tags)
            Article.objects.filter(id=item_id).update(
                title=form.cleaned_data.get("title"),
                author_id=form.cleaned_data.get("author"),
                classification_id=form.cleaned_data.get("classification"),
                content=form.cleaned_data.get("content"),
                count=form.cleaned_data.get("count"),
                status=form.cleaned_data.get("status"),
                editor=form.cleaned_data.get("editor"),
                last_update=datetime.now(),
            )
            messages.success(request, "修改成功")
            clear_article_caches()
            return HttpResponseRedirect(reverse("blog_list"))
        except Exception as ex:
            messages.warning(request, ex)
            return HttpResponseRedirect(reverse("blog_list"))


@login_required
def blog_del_view(request):
    """
    删除博客
    """
    item_ids = request.POST.getlist("item_ids")
    if not item_ids:
        return http_response(request, statuscode=ERRORCODE.PARAM_ERROR, msg="参数错误")

    try:
        Article.objects.filter(id__in=item_ids).delete()
        clear_article_caches()
        return http_response(request, statuscode=ERRORCODE.SUCCESS)
    except Exception as e:
        return http_response(request, statuscode=ERRORCODE.FAILED, msg="删除失败: %s" % e)


@login_required
def blog_update_status_view(request):
    """
    发布或撤回博客
    """
    form = UpdateBlogStatusForm(request.POST)
    if not form.is_valid():
        return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)

    blog_id = form.cleaned_data.get("blog_id")
    status = form.cleaned_data.get("status")

    try:
        if Article.objects.filter(id=blog_id).update(status=status) <= 0:
            return http_response(request, statuscode=ERRORCODE.NOT_FOUND)
        clear_article_caches()
        return http_response(request, statuscode=ERRORCODE.SUCCESS)
    except Exception as e:
        return http_response(request, statuscode=ERRORCODE.FAILED, msg="失败: %s" % e)
