from django.contrib import messages
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from article.caches import clear_cache
from utils.errorcode import ERRORCODE
from utils.paginator import paginate
from utils.response import http_response


def _delete_items(request, model, cache_keys=()):
    item_ids = request.POST.getlist("item_ids")
    if not item_ids:
        return http_response(request, statuscode=ERRORCODE.PARAM_ERROR, msg="参数错误")
    try:
        model.objects.filter(id__in=item_ids).delete()
        if cache_keys:
            clear_cache(*cache_keys)
        return http_response(request, statuscode=ERRORCODE.SUCCESS)
    except Exception as e:
        return http_response(request, statuscode=ERRORCODE.FAILED, msg="删除失败: %s" % e)


def _named_list(request, queryset, template, active, extra=None):
    name = request.GET.get("name")
    if name:
        queryset = queryset.filter(name__icontains=name)
    rows, total = paginate(queryset.order_by("-id"), request.GET.get("page") or 1)
    context = {
        "active_classes": [".blog", active],
        "params": request.GET,
        "data_list": rows,
        "total": total,
        "name": name,
    }
    if extra:
        context.update(extra)
    return render(request, template, context)


def _save_named(request, model, list_name, cache_key):
    item_id = request.POST.get("item_id")
    try:
        if not item_id:
            model.objects.create(name=request.POST.get("name"))
            messages.success(request, "添加成功")
        else:
            model.objects.filter(id=item_id).update(name=request.POST.get("name"))
            messages.success(request, "编辑成功")
        clear_cache(cache_key)
        return HttpResponseRedirect(reverse(list_name))
    except Exception as e:
        messages.error(request, "操作失败: %s" % e)
        return HttpResponseRedirect(reverse(list_name))


def _safe_back_url(url):
    if url and url.startswith("/") and not url.startswith("//") and "\\" not in url:
        return url
    return reverse("blog_list")
