from django.test import TestCase


class CorsTests(TestCase):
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
