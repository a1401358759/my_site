# -*- coding: utf-8 -*-

import requests
from loguru import logger


def _from_pconline(ip):
    response = requests.get(
        'https://whois.pconline.com.cn/ipJson.jsp',
        params={'ip': ip, 'json': 'true'},
        timeout=3,
    )
    response.encoding = 'gbk'
    data = response.json()
    province = (data.get('pro') or '').strip()
    city = (data.get('city') or '').strip()
    if province or city:
        return '中国', province, city
    return '', '', ''


def _from_ipwho(ip):
    data = requests.get('https://ipwho.is/%s' % ip, timeout=3).json()
    if data.get('success') is False:
        return '', '', ''
    return (
        (data.get('country') or '').strip(),
        (data.get('region') or '').strip(),
        (data.get('city') or '').strip(),
    )


def get_location_by_ip(ip):
    if not ip or ip in ('127.0.0.1', '::1'):
        return '', '', ''
    try:
        country, province, city = _from_pconline(ip)
        if country or province or city:
            return country[:20], province[:30], city[:30]
    except Exception as exp:
        logger.warning('pconline ip lookup failed: %s', exp)

    try:
        country, province, city = _from_ipwho(ip)
        return country[:20], province[:30], city[:30]
    except Exception as exp:
        logger.warning('ipwho lookup failed: %s', exp)
        return '', '', ''
