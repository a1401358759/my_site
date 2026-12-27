import urllib.parse

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from manager.forms import ChangePasswordForm, LoginForm

from .helpers import _safe_back_url


def login_view(request):
    """
    用户登录
    :param request:
    :return:
    """
    back_url = _safe_back_url(request.parameters.get("back_url"))
    user_info = request.session.get("user_info")
    if user_info:
        return HttpResponseRedirect(back_url)

    if request.method == "GET":
        form = LoginForm()
        return render(request, "manager/login.html", {"back_url": back_url, "form": form})

    if request.method == "POST":
        form = LoginForm(request.POST)
        if not form.is_valid():
            messages.warning(request, "登录失败")
            return HttpResponseRedirect(reverse("login_view"))

        user_name = form.cleaned_data.get("user_name")
        password = form.cleaned_data.get("password")
        user = authenticate(username=user_name, password=password)
        if not user:
            messages.error(request, "登录失败，请检查用户名密码后重试.")
            return HttpResponseRedirect(
                "%s?%s"
                % (
                    reverse("login_view"),
                    urllib.parse.urlencode({"back_url": back_url}),
                )
            )
        login(request, user)
        return HttpResponseRedirect(reverse("blog_list"))


@login_required
def logout_view(request):
    """
    用户登出
    :param request:
    :return:
    """
    logout(request)
    return HttpResponseRedirect("/manager")


@login_required
def change_passwd_view(request):
    """
    修改密码
    """
    if request.method == "POST":
        form = ChangePasswordForm(request.POST)
        if form.is_valid():
            user = User.objects.get(id=request.user.id)
            if user.check_password(form.cleaned_data["old_password"]):
                user.set_password(form.cleaned_data["new_password"])
                user.save()
                messages.success(request, "密码修改成功，请重新登录")
                return HttpResponseRedirect(reverse("logout_view"))
            else:
                messages.error(request, "原密码错误.")
                return HttpResponseRedirect(reverse("change_password"))
    else:
        form = ChangePasswordForm()
    data = {"form": form}
    return render(request, "manager/change_password.html", data)
