# -*- coding: utf-8 -*-

import requests
from loguru import logger


def get_location_by_ip(ip):
    if not ip or ip == "127.0.0.1":
        return "", "", ""
    try:
        ret_json = requests.get("http://freeapi.ipip.net/%s" % ip, timeout=3).json()
        return ret_json[0], ret_json[1], ret_json[2]
    except Exception as exp:
        logger.exception(exp)
        return "", "", ""
