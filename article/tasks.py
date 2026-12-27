import os
import requests
from article.models import Article
from article.constants import BlogStatus, DOMAIN
from celery import shared_task
from loguru import logger
from utils.send_email import SendEmailClient


def push_published_urls():
    token = os.getenv("BAIDU_PUSH_TOKEN", "")
    if not token:
        return "BAIDU_PUSH_TOKEN 为空，跳过推送"
    articles = Article.objects.filter(status=BlogStatus.PUBLISHED).order_by("-id")
    urls = [DOMAIN + article.get_absolute_url() for article in articles]
    api = "http://data.zz.baidu.com/urls?site=yangsihan.com&token=" + token
    response = requests.post(api, data="\n".join(urls), timeout=10)
    return response.content.decode()


@shared_task
def submit_urls_to_baidu():
    logger.info(push_published_urls())


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
    retry_jitter=True,
    max_retries=3,
)
def send_email_task(self, mail, mail_body, subject=None):
    subject = subject or "👉 咚！「杨学峰博客」上有新评论了"
    receivers = [mail]
    ok, error = SendEmailClient().send_email(subject, receivers, mail_body)
    if not ok:
        logger.error(
            "邮件发送任务失败 receiver={} subject={} error={} retry={}",
            mail,
            subject,
            error,
            self.request.retries,
        )
        raise RuntimeError(f"邮件发送失败: {error}")
    return True
