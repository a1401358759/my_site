"""
请求初始化预处理：
    1. GET、POST参数整合到params
"""

import json
from django.http import HttpResponseBadRequest, QueryDict
from django.utils.deprecation import MiddlewareMixin
from loguru import logger


class RequestInitMiddleware(MiddlewareMixin):
    """
    请求初始化预处理
    """

    def process_request(self, request):
        try:
            request.parameters = request.GET.copy()
            if request.method == "POST":
                # multipart/form-data 不解析 body
                if request.META.get("CONTENT_TYPE") and request.META.get(
                    "CONTENT_TYPE"
                ).startswith("multipart/form-data"):
                    return None
                elif (
                    request.META.get("CONTENT_TYPE")
                    == "application/x-www-form-urlencoded"
                ):
                    pass
                elif request.body.startswith(b"<"):
                    pass
                elif request.body.startswith(b"{") or request.body.startswith(b"["):
                    if request.body:
                        request.parameters.update(json.loads(request.body))
                elif b"=" in request.body:
                    request.parameters.update(QueryDict(request.body, encoding="utf-8"))

                for k in request.POST:
                    request.parameters.setlist(k, request.POST.getlist(k))
            return None
        except Exception as ex:
            logger.exception(ex)
            return HttpResponseBadRequest()
