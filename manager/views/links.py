from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseRedirect
from django.urls import reverse

from article.caches import clear_cache
from article.models import Links
from manager.forms import AddFriendLinkForm
from utils.common import form_error

from .helpers import _delete_items, _named_list


@login_required
def friend_link_list_view(request):
    """
    友情链接列表
    :param request:
    :return:
    """
    return _named_list(request, Links.objects.all(), "manager/link_list.html", ".link_list")


@login_required
def add_friend_link_view(request):
    """
    添加/编辑友情链接
    """
    form = AddFriendLinkForm(request.POST)
    if not form.is_valid():
        messages.warning(request, "</br>".join(form_error(form)))
        return HttpResponseRedirect(reverse("friend_link_list"))

    edit_id = form.cleaned_data.get("edit_id")
    try:
        if not edit_id:
            Links.objects.create(
                name=form.cleaned_data.get("name"),
                link=form.cleaned_data.get("link"),
                avatar=form.cleaned_data.get("avatar"),
                desc=form.cleaned_data.get("desc"),
            )
            messages.success(request, "添加成功")
        else:
            Links.objects.filter(id=edit_id).update(
                name=form.cleaned_data.get("name"),
                link=form.cleaned_data.get("link"),
                avatar=form.cleaned_data.get("avatar"),
                desc=form.cleaned_data.get("desc"),
            )
            messages.success(request, "编辑成功")
        clear_cache("tmp_links")  # 清除缓存
        return HttpResponseRedirect(reverse("friend_link_list"))
    except Exception as e:
        messages.error(request, "操作失败: %s" % e)
        return HttpResponseRedirect(reverse("friend_link_list"))


@login_required
def del_friend_link_view(request):
    """
    删除友情链接
    """
    return _delete_items(request, Links, ("tmp_links",))
