from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseRedirect
from django.urls import reverse

from article.caches import clear_cache
from article.constants import CarouselImgType
from article.models import CarouselImg
from manager.forms import AddCarouselForm
from utils.common import form_error
from utils.qiniu import upload_data

from .helpers import _delete_items, _named_list


@login_required
def carousel_list_view(request):
    """
    轮播图片列表
    :param request:
    :return:
    """
    return _named_list(
        request,
        CarouselImg.objects.all(),
        "manager/carousel_list.html",
        ".carousel_list",
        {"image_types": CarouselImgType.CHOICES},
    )


@login_required
def add_carousel_view(request):
    """
    添加轮播图片
    """
    form = AddCarouselForm(request.POST, request.FILES)
    if not form.is_valid():
        messages.error(request, "</br>".join(form_error(form)))
        return HttpResponseRedirect(reverse("carousel_list"))
    try:
        img_path = ""
        filestream = request.FILES.get("path")
        if filestream:
            _, img_path = upload_data(filestream, "blog")
        img_type = int(form.cleaned_data.get("img_type"))
        edit_id = request.POST.get("edit_id")

        if not edit_id:
            CarouselImg.objects.create(
                name=form.cleaned_data.get("name"),
                description=form.cleaned_data.get("description"),
                path=img_path,
                link=form.cleaned_data.get("link"),
                weights=form.cleaned_data.get("weights"),
                img_type=img_type,
            )
            messages.success(request, "添加成功")
        else:
            data = {
                "name": form.cleaned_data.get("name"),
                "description": form.cleaned_data.get("description"),
                "link": form.cleaned_data.get("link"),
                "weights": form.cleaned_data.get("weights"),
                "img_type": img_type,
            }
            if img_path:
                data["path"] = img_path
            CarouselImg.objects.filter(id=edit_id).update(**data)
            messages.success(request, "编辑成功")
        if img_type == CarouselImgType.BANNER:
            clear_cache("tmp_carouse_imgs")  # 清除缓存
        elif img_type == CarouselImgType.ADS:
            clear_cache("tmp_ads_imgs")  # 清除缓存
        return HttpResponseRedirect(reverse("carousel_list"))
    except Exception as e:
        messages.error(request, "操作失败: %s" % e)
        return HttpResponseRedirect(reverse("carousel_list"))


@login_required
def del_carousel_view(request):
    """
    删除轮播图片
    """
    return _delete_items(request, CarouselImg, ("tmp_carouse_imgs", "tmp_ads_imgs"))
