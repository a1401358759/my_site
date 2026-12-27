from article.comments import cached_comment_page, submit_comment
from article.forms import CommentForm, GetCommentsForm
from utils.common import form_error
from utils.errorcode import ERRORCODE
from utils.response import http_response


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
