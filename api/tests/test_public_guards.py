from datetime import datetime

from django.core.cache import cache
from django.test import Client, TestCase

from article.backends import get_tags_and_musics
from article.constants import BlogStatus, EditorKind
from article.models import Article, Author, Classification, Music
from article.sanitize import clean_html


class PublicGuardTests(TestCase):
    def setUp(self):
        cache.clear()
        self.author = Author.objects.create(name="Tester")
        self.classification = Classification.objects.create(name="Python")
        self.published = self._article("Published", BlogStatus.PUBLISHED)
        self.draft = self._article("Secret Draft", BlogStatus.DRAFT)

    def _article(self, title, status):
        article = Article.objects.create(
            title=title,
            author=self.author,
            classification=self.classification,
            content="hello <script>alert(1)</script>",
            editor=EditorKind.Markdown,
            status=status,
        )
        Article.objects.filter(pk=article.pk).update(
            publish_time=datetime(2024, 4, 3, 12, 0, 0)
        )
        article.refresh_from_db()
        return article

    def test_draft_is_hidden_from_detail_and_search(self):
        detail = self.client.get(self.draft.get_absolute_url())
        self.assertEqual(detail.status_code, 404)

        search = self.client.get("/search/", {"s": "Secret"})
        self.assertNotContains(search, self.draft.get_absolute_url())
        self.assertEqual(self.client.get("/feed/").status_code, 404)

    def test_love_login_failure_is_404(self):
        denied = self.client.post("/love/", {"name": "nobody", "pw": "wrong"})
        self.assertEqual(denied.status_code, 404)
        self.assertEqual(self.client.get("/love/").status_code, 405)
        page = self.client.get("/")
        self.assertContains(page, 'action="/love/"')
        self.assertNotContains(page, "fa-rss")

    def test_love_stops_after_five_failures(self):
        for _ in range(5):
            self.assertEqual(
                self.client.post(
                    "/love/", {"name": "nobody", "pw": "wrong"}
                ).status_code,
                404,
            )
        from django.contrib.auth.models import User

        User.objects.create_user("owner", password="secret")
        blocked = self.client.post("/love/", {"name": "owner", "pw": "secret"})
        self.assertEqual(blocked.status_code, 404)

    def test_comment_post_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            "/add-comments/",
            {
                "nickname": "访客",
                "email": "guest@example.com",
                "content": "hi",
                "target": "/about/",
            },
        )
        self.assertEqual(response.status_code, 403)

    def test_music_cache_returns_a_list_on_hit(self):
        Music.objects.create(
            name="Song",
            url="https://example.com/a.mp3",
            cover="https://example.com/a.png",
        )
        _, first = get_tags_and_musics("tmp_tags", "tmp_musics")
        _, second = get_tags_and_musics("tmp_tags", "tmp_musics")
        self.assertIsInstance(first, list)
        self.assertEqual(first, second)

    def test_clean_html_drops_script(self):
        cleaned = clean_html(
            '<p>ok</p><script>alert(1)</script><code class="k">x</code>'
        )
        self.assertNotIn("<script>", cleaned)
        self.assertIn('class="k"', cleaned)

    def test_clean_html_keeps_safe_style_and_drops_unsafe_style(self):
        cleaned = clean_html(
            '<p style="color:#ff0000;font-size:16px;width:expression(alert(1));'
            'background:url(javascript:alert(1))">红</p>'
        )
        self.assertIn("color:#ff0000", cleaned)
        self.assertIn("font-size:16px", cleaned)
        self.assertNotIn("expression", cleaned)
        self.assertNotIn("javascript", cleaned)
        self.assertNotIn("url(", cleaned)

    def test_client_ip_uses_one_forwarded_address(self):
        from django.test import RequestFactory
        from utils.dlibs.tools.tools import get_clientip

        request = RequestFactory().get(
            "/",
            REMOTE_ADDR="172.18.0.2",
            HTTP_X_FORWARDED_FOR="203.0.113.10, 198.51.100.20",
        )
        self.assertEqual(get_clientip(request), "198.51.100.20")

    def test_page_size_is_capped(self):
        from utils.dlibs.tools.paginator import normalize_page_size

        self.assertEqual(normalize_page_size(1000), 50)
        self.assertEqual(normalize_page_size("bad"), 10)

    def test_login_rejects_external_back_url(self):
        from manager.views import _safe_back_url

        self.assertEqual(_safe_back_url("https://evil.example"), "/manager/blog-list/")
        self.assertEqual(_safe_back_url("//evil.example"), "/manager/blog-list/")
        self.assertEqual(_safe_back_url("/manager/blog-list/"), "/manager/blog-list/")

    def test_cors_allows_new_blog_origin(self):
        response = self.client.get(
            "/api/mysite/v1/home/?page_num=1&page_size=8",
            HTTP_ORIGIN="https://blog.yangsihan.com",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "https://blog.yangsihan.com",
        )

    def test_comment_api_rejects_unknown_origin(self):
        response = self.client.post(
            "/api/mysite/v1/comments/",
            data='{"nickname":"访客","email":"guest@example.com","content":"hi","target":"/about/"}',
            content_type="application/json",
            HTTP_ORIGIN="https://evil.example",
        )
        self.assertEqual(response.json()["code"], 2)
