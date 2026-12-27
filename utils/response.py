import json
import time

from django.http import HttpResponse


def render_json(data, status=200):
    return HttpResponse(json.dumps(data), content_type="text/json", status=status)


def http_response(
    request,
    context=None,
    statuscode=None,
    code=None,
    msg=None,
    msg_cn=None,
    content_type=None,
):
    if context is None:
        context = {}
    content_dict = {
        "code": code if code is not None else statuscode.code if statuscode else "",
        "msg": msg if msg is not None else statuscode.msg if statuscode else "",
        "msg_cn": msg_cn if msg_cn is not None else statuscode.msgcn if statuscode else "",
        "timestamp": int(time.time()),
    }
    content_dict.update(context)
    return HttpResponse(json.dumps(content_dict), content_type=content_type or "application/json")
