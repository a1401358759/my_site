from django.conf import settings
from django.views.decorators.csrf import csrf_exempt

from article.comments import cached_comment_page, submit_comment
from article.forms import CommentForm, GetCommentsForm
from utils.common import form_error
from utils.errorcode import ERRORCODE
from utils.response import http_response


def _comment_origin_allowed(request):
    origin = request.headers.get("Origin")
    if not origin:
        return True
    allowed = set(settings.CORS_ALLOWED_ORIGINS)
    allowed.add(f"{request.scheme}://{request.get_host()}")
    return origin in allowed


@csrf_exempt
def comments_v1(request):
    # 新前端跨域提交 JSON，读不到本站 CSRF cookie。评论不依赖登录态，但只接受本站和已允许的前端来源。
    if request.method == "GET":
        form = GetCommentsForm(request.GET)
        if not form.is_valid():
            return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)

        page_num = form.cleaned_data.get("page_num") or 1
        page_size = form.cleaned_data.get("page_size") or 10
        target = form.cleaned_data.get("target")
        comment_list, total = cached_comment_page(
            target, page_num, page_size, include_location=True
        )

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

    if request.method == "POST":
        if not _comment_origin_allowed(request):
            return http_response(request, statuscode=ERRORCODE.FAILED, msg_cn="请求来源不被允许")
        form_data = request.POST if request.POST else request.parameters
        form = CommentForm(form_data)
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

    return http_response(request, statuscode=ERRORCODE.PARAM_ERROR)
