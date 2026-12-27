import time
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from article.constants import CommentStatus
from article.models import Comments


class CommentModerationTests(TestCase):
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
            patch("article.comments.send_email_task"),
        ):
            return self.client.post(self.url, data)

    def test_honeypot_is_silently_discarded(self):
        response = self._post(contact_confirm="http://spam.example")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["code"], 0)
        self.assertEqual(Comments.objects.count(), 0)

    def test_timing_rejects_missing_fast_and_expired_forms(self):
        missing = self._post(form_opened_at="")
        self.assertNotEqual(missing.json()["code"], 0)

        too_fast = self._post(form_opened_at=int(time.time() * 1000))
        self.assertNotEqual(too_fast.json()["code"], 0)

        expired = self._post(
            form_opened_at=int(time.time() * 1000) - 25 * 60 * 60 * 1000
        )
        self.assertNotEqual(expired.json()["code"], 0)
        self.assertEqual(Comments.objects.count(), 0)

    def test_blocked_email_domain_is_rejected(self):
        response = self._post(email="sample@email.tst")
        self.assertNotEqual(response.json()["code"], 0)
        self.assertIn("常用邮箱", response.json()["msg_cn"])
        self.assertEqual(Comments.objects.count(), 0)

    def test_duplicate_comment_is_rejected_even_from_another_ip(self):
        first = self._post(client_ip="1.1.1.1")
        self.assertEqual(first.json()["code"], 0)
        second = self._post(client_ip="2.2.2.2")
        self.assertNotEqual(second.json()["code"], 0)
        self.assertIn("重复", second.json()["msg_cn"])
        self.assertEqual(Comments.objects.count(), 1)

    def test_spam_keyword_goes_to_pending_and_is_hidden_until_approved(self):
        response = self._post(content="加微信 免费领取福利")
        self.assertEqual(response.json()["code"], 0)
        self.assertIn("审核", response.json()["msg_cn"])
        comment = Comments.objects.get()
        self.assertEqual(comment.status, CommentStatus.PENDING)

        listed = self.client.get(self.url, {"target": "/about/"}).json()
        self.assertEqual(listed["total"], 0)

        owner = User.objects.create_user("owner", password="secret")
        self.client.force_login(owner)
        admin_list = self.client.get("/manager/comment-list/")
        self.assertEqual(admin_list.status_code, 200)
        self.assertContains(admin_list, "加微信")
        approve = self.client.post(
            "/manager/comment-update-status/",
            {
                "item_id": comment.id,
                "status": CommentStatus.APPROVED,
            },
        )
        self.assertEqual(approve.json()["code"], 0)
        comment.refresh_from_db()
        self.assertEqual(comment.status, CommentStatus.APPROVED)
        listed = self.client.get(self.url, {"target": "/about/"}).json()
        self.assertEqual(listed["total"], 1)

    def test_too_many_links_goes_to_pending(self):
        response = self._post(
            content="http://a.example http://b.example http://c.example"
        )
        self.assertEqual(response.json()["code"], 0)
        self.assertEqual(Comments.objects.get().status, CommentStatus.PENDING)

    def test_reply_to_pending_comment_is_rejected(self):
        self._post(content="加微信 联系我")
        pending = Comments.objects.get()
        response = self._post(
            client_ip="3.3.3.3", content="回复你", parent_comment_id=pending.id
        )
        self.assertNotEqual(response.json()["code"], 0)
        self.assertEqual(Comments.objects.count(), 1)

    def test_manager_can_delete_comments(self):
        self._post()
        comment = Comments.objects.get()
        owner = User.objects.create_user("owner", password="secret")
        self.client.force_login(owner)
        response = self.client.post("/manager/comment-del/", {"item_ids": [comment.id]})
        self.assertEqual(response.json()["code"], 0)
        self.assertEqual(Comments.objects.count(), 0)
