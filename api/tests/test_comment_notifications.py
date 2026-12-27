import os
import time
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from article.constants import CommentStatus
from article.models import Comments
from article.tasks import send_email_task
from config.common_conf import BLOGGER_EMAIL
from utils.send_email import SendEmailClient


class CommentNotificationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.url = "/api/mysite/v1/comments/"
        self.payload = {
            "nickname": "访客",
            "email": "guest@example.com",
            "website": "",
            "content": "这是一条正常评论",
            "target": "/about/",
            "contact_confirm": "",
            "form_opened_at": int(time.time() * 1000) - 5000,
        }

    def _post(self, client_ip="1.1.1.1", **overrides):
        data = {**self.payload, **overrides}
        with (
            patch("article.comments.get_clientip", return_value=client_ip),
            patch(
                "article.comments.get_location_by_ip",
                return_value=("中国", "北京", "北京"),
            ),
            patch("article.comments.send_email_task") as email_task,
        ):
            response = self.client.post(self.url, data)
        return response, email_task

    def test_pending_comment_notifies_blogger_for_review(self):
        response, email_task = self._post(content="加微信 免费领取福利")
        self.assertEqual(response.json()["code"], 0)
        self.assertEqual(email_task.delay.call_count, 1)
        args, kwargs = email_task.delay.call_args
        self.assertEqual(args[0], BLOGGER_EMAIL)
        self.assertIn("待审核", kwargs.get("subject", ""))
        self.assertIn("加微信", args[1])
        self.assertIn("/manager/comment-list/", args[1])
        self.assertIn("命中敏感词", args[1])

    def test_approved_reply_notifies_parent(self):
        parent_response, _ = self._post(content="父评论")
        self.assertEqual(parent_response.json()["code"], 0)
        parent = Comments.objects.get(content="父评论")
        cache.clear()

        reply_response, reply_task = self._post(
            client_ip="2.2.2.2", content="回复你", parent_comment_id=parent.id
        )
        self.assertEqual(reply_response.json()["code"], 0)
        self.assertEqual(reply_task.delay.call_count, 1)
        args, _kwargs = reply_task.delay.call_args
        self.assertEqual(args[0], "guest@example.com")
        self.assertIn("父评论", args[1])
        self.assertIn("回复你", args[1])

    def test_approving_pending_reply_notifies_parent(self):
        self._post(content="父评论")
        parent = Comments.objects.get(content="父评论")
        cache.clear()
        reply_response, pending_task = self._post(
            client_ip="2.2.2.2",
            content="加微信 回复你",
            parent_comment_id=parent.id,
        )
        self.assertEqual(reply_response.json()["code"], 0)
        self.assertIn("待审核", pending_task.delay.call_args.kwargs.get("subject", ""))
        reply = Comments.objects.get(content__contains="回复你")
        self.assertEqual(reply.status, CommentStatus.PENDING)

        owner = User.objects.create_user("owner", password="secret")
        self.client.force_login(owner)
        with patch("article.comments.send_email_task") as approve_task:
            approve_response = self.client.post(
                "/manager/comment-update-status/",
                {
                    "item_id": reply.id,
                    "status": CommentStatus.APPROVED,
                },
            )
        self.assertEqual(approve_response.json()["code"], 0)
        reply.refresh_from_db()
        self.assertEqual(reply.status, CommentStatus.APPROVED)
        self.assertEqual(approve_task.delay.call_count, 1)
        args, _kwargs = approve_task.delay.call_args
        self.assertEqual(args[0], "guest@example.com")
        self.assertIn("加微信 回复你", args[1])

    def test_send_email_client_logs_failure(self):
        with (
            patch.dict(os.environ, {"MAIL_PASSWORD": "".join(["te", "st", "pass"])}),
            patch(
                "utils.send_email.smtplib.SMTP_SSL", side_effect=OSError("network down")
            ),
            patch("utils.send_email.logger") as mocked_logger,
        ):
            ok, error = SendEmailClient().send_email(
                "subject", ["a@example.com"], "<p>x</p>"
            )
        self.assertFalse(ok)
        self.assertIn("network down", error)
        self.assertTrue(mocked_logger.exception.called)

    def test_email_task_raises_for_retry_when_send_fails(self):
        with patch("article.tasks.SendEmailClient") as client_cls:
            client_cls.return_value.send_email.return_value = (False, "smtp down")
            with self.assertRaises(RuntimeError):
                send_email_task.run("a@example.com", "body", subject="test")
