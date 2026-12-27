import time
from datetime import datetime
from unittest.mock import patch

from django.test import TestCase

from article.constants import BlogStatus, EditorKind
from article.models import Article, Author, Classification, Tag


class V1ApiTests(TestCase):
    def setUp(self):
        self.author = Author.objects.create(name="Tester")
        self.classification = Classification.objects.create(name="Python")
        self.tag = Tag.objects.create(name="Django")

    def _create_article(self, title, publish_time, content="content", editor=EditorKind.Markdown):
        article = Article.objects.create(
            title=title,
            author=self.author,
            classification=self.classification,
            content=content,
            count=10,
            editor=editor,
            status=BlogStatus.PUBLISHED,
        )
        article.tags.add(self.tag)
        Article.objects.filter(pk=article.pk).update(
            publish_time=publish_time,
            last_update=publish_time,
        )
        article.refresh_from_db()
        return article

    def test_home_feed_supports_year_month_filter(self):
        april_article = self._create_article("April Post", datetime(2024, 4, 3, 12, 0, 0))
        self._create_article("May Post", datetime(2024, 5, 4, 12, 0, 0))

        response = self.client.get(
            "/api/mysite/v1/home/",
            {
                "year": 2024,
                "month": 4,
                "page_size": 20,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["code"], 0)
        article_ids = [item["blog_id"] for item in payload["articles"]]
        self.assertEqual(article_ids, [april_article.id])

    def test_home_feed_returns_summary_without_full_content(self):
        markdown_content = '### 标题\n\n```python\nprint("hi")\n```\n\n正文段落'
        article = self._create_article(
            "Markdown Post", datetime(2024, 4, 10, 12, 0, 0), content=markdown_content
        )

        response = self.client.get(
            "/api/mysite/v1/home/",
            {
                "page_size": 20,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["code"], 0)
        article_item = next(item for item in payload["articles"] if item["blog_id"] == article.id)
        self.assertIn("summary", article_item)
        self.assertIn("editor", article_item)
        self.assertNotIn("content", article_item)
        self.assertTrue(article_item["summary"])
        self.assertEqual(article_item["editor"], EditorKind.Markdown)
        self.assertNotIn("summary_html", article_item)

    def test_meta_feed_endpoint_returns_page_metadata(self):
        self._create_article("Meta Post", datetime(2024, 4, 10, 12, 0, 0))
        response = self.client.get("/api/mysite/v1/meta/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["code"], 0)
        self.assertIn("popular_articles", payload)
        self.assertIn("classification_list", payload)
        self.assertIn("tag_list", payload)
        self.assertIn("link_list", payload)
        self.assertIn("site_stats", payload)

    def test_home_feed_returns_slim_payload(self):
        self._create_article("Slim Post", datetime(2024, 4, 10, 12, 0, 0))
        response = self.client.get("/api/mysite/v1/home/", {"page_num": 1, "page_size": 8})
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertIn("articles", payload)
        self.assertIn("popular_articles", payload)
        self.assertIn("classification_list", payload)
        self.assertIn("site_stats", payload)
        self.assertNotIn("tags", payload["articles"][0])
        self.assertNotIn("link_list", payload)
        self.assertNotIn("banner_list", payload)
        self.assertNotIn("archive_list", payload)

    def test_archive_timeline_groups_articles_by_month(self):
        self._create_article("April Post", datetime(2024, 4, 10, 12, 0, 0))
        may_article = self._create_article("May Post", datetime(2024, 5, 8, 9, 30, 0))

        response = self.client.get("/api/mysite/v1/archive/")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["code"], 0)
        self.assertTrue(payload["archive_timeline"])
        latest_month = payload["archive_timeline"][0]
        self.assertEqual((latest_month["year"], latest_month["month"]), (2024, 5))
        self.assertEqual(latest_month["article_count"], 1)
        self.assertEqual(latest_month["articles"][0]["blog_id"], may_article.id)
        self.assertIn("publish_day", latest_month["articles"][0])

    def test_article_detail_returns_raw_content_for_frontend_render(self):
        markdown_content = '### 标题\n\n```python\nprint("hello")\n```\n\n正文段落'
        article = self._create_article(
            "Detail Markdown Post",
            datetime(2024, 4, 12, 12, 0, 0),
            content=markdown_content,
        )

        response = self.client.get(f"/api/mysite/v1/articles/{article.id}/")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["code"], 0)
        self.assertIn("content", payload["article"])
        self.assertIn("editor", payload["article"])
        self.assertEqual(payload["article"]["content"], markdown_content)
        self.assertEqual(payload["article"]["editor"], EditorKind.Markdown)
        self.assertNotIn("content_html", payload["article"])

    def test_blog_list_sanitizes_rich_text(self):
        self._create_article(
            "Legacy Rich Post",
            datetime(2024, 4, 12, 12, 0, 0),
            content="<p>正文</p><script>alert(1)</script>",
            editor=EditorKind.RichText,
        )
        response = self.client.get("/api/mysite/blog-list/")
        content = response.json()["blog_list"][0]["content"]
        self.assertIn("正文", content)
        self.assertNotIn("<script>", content)

    def test_article_detail_sanitizes_rich_text(self):
        article = self._create_article(
            "Rich Post",
            datetime(2024, 4, 12, 12, 0, 0),
            content='<p style="color:#ff0000">正文</p><script>alert(1)</script>',
            editor=EditorKind.RichText,
        )

        response = self.client.get(f"/api/mysite/v1/articles/{article.id}/")
        content = response.json()["article"]["content"]
        self.assertIn("color:#ff0000", content)
        self.assertNotIn("<script>", content)

    def test_related_articles_rank_by_shared_tags_then_category_and_fill_recent(self):
        linux_class = Classification.objects.create(name="Linux")
        linux_tag = Tag.objects.create(name="Linux")
        react_tag = Tag.objects.create(name="React")

        def make(title, day, classification, tags, status=BlogStatus.PUBLISHED):
            item = Article.objects.create(
                title=title,
                author=self.author,
                classification=classification,
                content="related content",
                editor=EditorKind.Markdown,
                status=status,
            )
            item.tags.add(*tags)
            Article.objects.filter(pk=item.pk).update(
                publish_time=datetime(2024, 1, day, 12, 0, 0),
                last_update=datetime(2024, 1, day, 12, 0, 0),
            )
            return item

        main = make("Main", 1, self.classification, [self.tag, linux_tag])
        two_tags = make("Two Tags", 2, linux_class, [self.tag, linux_tag])
        one_tag = make("One Tag", 3, linux_class, [self.tag])
        same_class = make("Same Class", 4, self.classification, [])
        unrelated_recent = make("Unrelated Recent", 10, linux_class, [react_tag])
        make(
            "Draft With Tags",
            11,
            self.classification,
            [self.tag, linux_tag],
            status=BlogStatus.DRAFT,
        )

        response = self.client.get(f"/api/mysite/v1/articles/{main.id}/")
        related_ids = [item["blog_id"] for item in response.json()["related_articles"]]
        self.assertEqual(related_ids, [two_tags.id, one_tag.id, same_class.id, unrelated_recent.id])

    def test_message_endpoint_handles_empty_and_existing_message(self):
        empty = self.client.get("/api/mysite/v1/message/")
        self.assertEqual(empty.status_code, 200)
        self.assertIsNone(empty.json()["owner_message"])

        from article.models import OwnerMessage

        OwnerMessage.objects.create(summary="简介", message="欢迎留言")
        response = self.client.get("/api/mysite/v1/message/")
        payload = response.json()
        self.assertEqual(payload["code"], 0)
        self.assertEqual(payload["owner_message"]["message"], "欢迎留言")

    def test_banners_and_blog_list_endpoints(self):
        from article.constants import CarouselImgType
        from article.models import CarouselImg

        CarouselImg.objects.create(
            name="Banner",
            description="desc",
            path="https://img.example.com/banner.png",
            img_type=CarouselImgType.BANNER,
        )
        self._create_article("List Post", datetime(2024, 4, 10, 12, 0, 0))
        banners = self.client.get("/api/mysite/get-banners/").json()
        self.assertEqual(banners["code"], 0)
        self.assertEqual(banners["banner_list"][0]["name"], "Banner")
        listing = self.client.get("/api/mysite/blog-list/", {"page_num": 1, "page_size": 5}).json()
        self.assertEqual(listing["total"], 1)
        self.assertEqual(listing["blog_list"][0]["title"], "List Post")

    def test_comments_v1_endpoint_supports_create_and_list(self):
        article = self._create_article("Comment Target", datetime(2024, 6, 1, 12, 0, 0))
        target = f"/articles/{article.id}"

        with (
            patch(
                "article.comments.get_location_by_ip",
                return_value=("中国", "北京", "北京"),
            ),
            patch("article.comments.send_email_task"),
        ):
            create_response = self.client.post(
                "/api/mysite/v1/comments/",
                {
                    "nickname": "访客A",
                    "email": "guest@example.com",
                    "website": "https://example.com",
                    "content": "这是第一条评论",
                    "target": target,
                    "contact_confirm": "",
                    "form_opened_at": int(time.time() * 1000) - 5000,
                },
            )

        self.assertEqual(create_response.status_code, 200)
        self.assertIn("application/json", create_response["Content-Type"])
        create_payload = create_response.json()
        self.assertEqual(create_payload["code"], 0)

        list_response = self.client.get(
            "/api/mysite/v1/comments/",
            {
                "target": target,
                "page_num": 1,
                "page_size": 10,
            },
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertIn("application/json", list_response["Content-Type"])
        list_payload = list_response.json()
        self.assertEqual(list_payload["code"], 0)
        self.assertEqual(len(list_payload["comment_list"]), 1)
        self.assertEqual(list_payload["comment_list"][0]["nickname"], "访客A")
