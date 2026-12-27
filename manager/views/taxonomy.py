from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseRedirect
from django.urls import reverse

from article.models import Author, Classification, Tag
from manager.forms import AddAuthorForm
from utils.common import form_error

from .helpers import _delete_items, _named_list, _save_named


@login_required
def author_list_view(request):
    """
    作者列表
    :param request:
    :return:
    """
    return _named_list(request, Author.objects.all(), "manager/author_list.html", ".author_list")


@login_required
def add_author_view(request):
    """
    添加作者
    """
    form = AddAuthorForm(request.POST)
    if not form.is_valid():
        messages.warning(request, "</br>".join(form_error(form)))
        return HttpResponseRedirect(reverse("author_list"))

    item_id = form.cleaned_data.get("item_id")
    try:
        if not item_id:
            Author.objects.create(
                name=form.cleaned_data.get("name"),
                email=form.cleaned_data.get("email"),
                website=form.cleaned_data.get("website"),
            )
            messages.success(request, "添加成功")
        else:
            Author.objects.filter(id=item_id).update(
                name=form.cleaned_data.get("name"),
                email=form.cleaned_data.get("email"),
                website=form.cleaned_data.get("website"),
            )
            messages.success(request, "编辑成功")
        return HttpResponseRedirect(reverse("author_list"))
    except Exception as e:
        messages.error(request, "操作失败: %s" % e)
        return HttpResponseRedirect(reverse("author_list"))


@login_required
def del_author_view(request):
    """
    删除作者
    """
    return _delete_items(request, Author)


@login_required
def classification_list_view(request):
    """
    文章分类列表
    :param request:
    :return:
    """
    return _named_list(
        request,
        Classification.objects.all(),
        "manager/classification_list.html",
        ".classification_list",
    )


@login_required
def add_classification_view(request):
    """
    添加文章分类
    """
    return _save_named(request, Classification, "classification_list", "tmp_classification")


@login_required
def del_classification_view(request):
    """
    删除文章分类
    """
    return _delete_items(request, Classification, ("tmp_classification",))


@login_required
def tag_list_view(request):
    """
    文章标签列表
    :param request:
    :return:
    """
    return _named_list(request, Tag.objects.all(), "manager/tag_list.html", ".tag_list")


@login_required
def add_tag_view(request):
    """
    添加文章标签
    """
    return _save_named(request, Tag, "tag_list", "tmp_tags")


@login_required
def del_tag_view(request):
    """
    删除文章标签
    """
    return _delete_items(request, Tag, ("tmp_tags",))
