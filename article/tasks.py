# -*- coding: utf-8 -*-

import os
import requests
from article.models import Article
from article.constants import BlogStatus, DOMAIN
from celery import shared_task
from loguru import logger
from utils.send_email import SendEmailClient


def push_published_urls():
    token = os.getenv('BAIDU_PUSH_TOKEN', '')
    if not token:
        return 'BAIDU_PUSH_TOKEN 为空，跳过推送'
    articles = Article.objects.filter(status=BlogStatus.PUBLISHED).order_by('-id')
    urls = [DOMAIN + article.get_absolute_url() for article in articles]
    api = 'http://data.zz.baidu.com/urls?site=yangsihan.com&token=' + token
    response = requests.post(api, data='\n'.join(urls), timeout=10)
    return response.content.decode()


@shared_task
def submit_urls_to_baidu():
    logger.info(push_published_urls())


@shared_task
def send_email_task(mail, mail_body):
    send_client = SendEmailClient()
    subject = '👉 咚！「杨学峰博客」上有新评论了'
    receivers = [mail]
    result = send_client.send_email(subject, receivers, mail_body)
    print(result)
    return result
