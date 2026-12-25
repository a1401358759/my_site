# -*- coding: utf-8 -*-

import ipaddress


def _from_trusted_proxy(request):
    remote = request.META.get('REMOTE_ADDR') or ''
    try:
        address = ipaddress.ip_address(remote)
    except ValueError:
        return False
    return address.is_private or address.is_loopback


def _valid_ip(value):
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return ''


def get_clientip(request):
    """获得客户端 IP。只有请求来自内网代理时才信任转发头，并且只取一个地址。"""
    remote = request.META.get('REMOTE_ADDR') or ''
    if not _from_trusted_proxy(request):
        return _valid_ip(remote) or remote

    forwarded = request.META.get('HTTP_X_FORWARDED_FOR') or ''
    # nginx 使用 $proxy_add_x_forwarded_for，它看到的客户端地址在最右侧。
    for item in reversed(forwarded.split(',')):
        ip = _valid_ip(item.strip())
        if ip:
            return ip
    return _valid_ip(remote) or remote
