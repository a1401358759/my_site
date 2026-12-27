from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_POST

from article.caches import clear_cache
from article.comments import send_reply_notification
from article.constants import CommentStatus
from article.models import Comments
from utils.errorcode import ERRORCODE
from utils.paginator import paginate
from utils.response import http_response


def _comment_cache_keys(targets):
    keys = []
    for target in targets:
        if target:
            keys.extend([f"tmp_comment_html:0:{target}", f"tmp_comment_html:1:{target}"])
    return keys


@login_required
def comment_list_view(request):
    keyword = (request.GET.get("keyword") or "").strip()
    selected_status = (request.GET.get("status") or "").strip()
    query = Q()
    if keyword:
        query &= (
            Q(content__icontains=keyword)
            | Q(user__nickname__icontains=keyword)
            | Q(user__email__icontains=keyword)
            | Q(target__icontains=keyword)
        )
    valid_statuses = {str(choice[0]) for choice in CommentStatus.CHOICES}
    if selected_status in valid_statuses:
        query &= Q(status=int(selected_status))
    comments = (
        Comments.objects.select_related("user", "parent__user", "reply_to")
        .filter(query)
        .order_by("-id")
    )
    data_list, total = paginate(comments, request.GET.get("page") or 1)
    return render(
        request,
        "manager/comment_list.html",
        {
            "active_classes": [".comment_list"],
            "params": request.GET,
            "data_list": data_list,
            "total": total,
            "keyword": keyword,
            "selected_status": selected_status,
            "status_choices": CommentStatus.CHOICES,
        },
    )


def _parse_comment_ids(request):
    item_ids = request.POST.getlist("item_ids")
    single_id = request.POST.get("item_id")
    if single_id:
        item_ids = [single_id]
    try:
        return [int(item_id) for item_id in item_ids]
    except TypeError, ValueError:
        return []


@login_required
@require_POST
def comment_update_status_view(request):
    item_ids = _parse_comment_ids(request)
    valid_statuses = {choice[0] for choice in CommentStatus.CHOICES}
    try:
        status = int(request.POST.get("status"))
    except TypeError, ValueError:
        return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)
    if not item_ids or status not in valid_statuses:
        return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)
    try:
        comments_to_approve = []
        if status == CommentStatus.APPROVED:
            comments_to_approve = list(
                Comments.objects.select_related("user", "parent__user")
                .filter(id__in=item_ids)
                .exclude(status=CommentStatus.APPROVED)
            )
        targets = list(
            Comments.objects.filter(id__in=item_ids).values_list("target", flat=True).distinct()
        )
        Comments.objects.filter(id__in=item_ids).update(status=status)
        clear_cache(*_comment_cache_keys(targets))
        for comment in comments_to_approve:
            if comment.parent_id and comment.parent:
                send_reply_notification(comment.parent, comment.user.nickname, comment.content)
        return http_response(request, statuscode=ERRORCODE.SUCCESS)
    except Exception as e:
        return http_response(request, statuscode=ERRORCODE.FAILED, msg="操作失败: %s" % e)


@login_required
@require_POST
def comment_del_view(request):
    item_ids = _parse_comment_ids(request)
    if not item_ids:
        return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)
    try:
        targets = list(
            Comments.objects.filter(id__in=item_ids).values_list("target", flat=True).distinct()
        )
        Comments.objects.filter(id__in=item_ids).delete()
        clear_cache(*_comment_cache_keys(targets))
        return http_response(request, statuscode=ERRORCODE.SUCCESS)
    except Exception as e:
        return http_response(request, statuscode=ERRORCODE.FAILED, msg="删除失败: %s" % e)


@login_required
def clear_caches_view(request):
    """
    清除全部缓存
    """
    try:
        clear_cache("tmp_*")
        return http_response(request, statuscode=ERRORCODE.SUCCESS)
    except Exception as exp:
        return http_response(request, statuscode=ERRORCODE.FAILED, msg=exp)
