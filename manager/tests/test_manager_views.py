from django.test import TestCase
from django.urls import reverse

from manager.views import _safe_back_url


class ManagerViewTests(TestCase):
    def test_login_rejects_external_back_url(self):
        self.assertEqual(_safe_back_url("https://evil.example"), "/manager/blog-list/")
        self.assertEqual(_safe_back_url("//evil.example"), "/manager/blog-list/")
        self.assertEqual(_safe_back_url("/manager/blog-list/"), "/manager/blog-list/")
        self.assertEqual(_safe_back_url("/manager/comment-list/"), "/manager/comment-list/")

    def test_manager_pages_require_login(self):
        for name in ("blog_list", "comment_list", "friend_link_list", "ownmessage_list"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn("/manager/login/", response["Location"])
