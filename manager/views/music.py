from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseRedirect
from django.urls import reverse

from article.caches import clear_cache
from article.models import Music
from manager.forms import AddMusicForm
from utils.common import form_error

from .helpers import _delete_items, _named_list


@login_required
def music_list_view(request):
    """
    背景音乐列表
    :param request:
    :return:
    """
    return _named_list(request, Music.objects.all(), "manager/music_list.html", ".music_list")


@login_required
def add_music_view(request):
    """
    添加背景音乐
    """
    form = AddMusicForm(request.POST)
    if not form.is_valid():
        messages.error(request, "</br>".join(form_error(form)))
        return HttpResponseRedirect(reverse("music_list"))
    try:
        Music.objects.create(
            name=form.cleaned_data.get("name"),
            url=form.cleaned_data.get("url"),
            cover=form.cleaned_data.get("cover"),
            artist=form.cleaned_data.get("artist"),
        )
        messages.success(request, "添加成功")
        clear_cache("tmp_musics")  # 清除缓存
        return HttpResponseRedirect(reverse("music_list"))
    except Exception as e:
        messages.error(request, "添加失败: %s" % e)
        return HttpResponseRedirect(reverse("music_list"))


@login_required
def del_music_view(request):
    """
    删除背景音乐
    """
    return _delete_items(request, Music, ("tmp_musics",))
