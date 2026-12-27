from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from utils.qiniu import upload_data
from utils.response import render_json


@login_required
@csrf_exempt
@require_POST
def upload_file(request):
    """
    editor.md上传图片接口
    """
    filestream = request.FILES.get("editormd-image-file")
    if not filestream:
        return render_json({"success": 0, "message": "请选择文件", "url": ""})
    if _upload_too_large(filestream):
        return render_json({"success": 0, "message": "文件不能大于 5MB", "url": ""})

    _, img_path = upload_data(filestream, "blog")
    return render_json({"success": 1, "message": "上传成功", "url": img_path})


@login_required
@csrf_exempt
@require_POST
def upload_rich_file(request):
    """
    wangEditor上传图片接口, 支持批量上传
    """
    files = request.FILES
    if not files:
        return render_json({"errno": 1, "data": []})

    img_path_list = []
    for item in files:
        filestream = files.get(item)
        if _upload_too_large(filestream):
            return render_json({"errno": 1, "data": []})
        _, img_path = upload_data(filestream, "blog")
        img_path_list.append(img_path)

    return render_json({"errno": 0, "data": img_path_list})


MAX_UPLOAD_SIZE = 5 * 1024 * 1024


def _upload_too_large(filestream):
    return filestream.size > MAX_UPLOAD_SIZE
