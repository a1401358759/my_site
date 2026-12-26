from datetime import datetime

from django.test import TestCase, override_settings

from article.constants import BlogStatus, EditorKind
from article.models import Article, Author, Classification


@override_settings(SITE_URL='https://blog.example.com')
class SeoTests(TestCase):
    def setUp(self):
        author = Author.objects.create(name='Tester')
        classification = Classification.objects.create(name='Python')

        def create(title, status, day):
            article = Article.objects.create(
                title=title,
                author=author,
                classification=classification,
                content='hello',
                editor=EditorKind.Markdown,
                status=status,
            )
            Article.objects.filter(pk=article.pk).update(
                publish_time=datetime(2024, 4, day, 12, 0, 0),
                last_update=datetime(2024, 4, day, 12, 0, 0),
            )
            article.refresh_from_db()
            return article

        self.published = create('Published', BlogStatus.PUBLISHED, 3)
        self.draft = create('Draft', BlogStatus.DRAFT, 4)

    def test_sitemap_lists_published_articles_and_static_pages(self):
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/xml', response['Content-Type'])
        body = response.content.decode()
        self.assertIn('https://blog.example.com/', body)
        self.assertIn('https://blog.example.com/archive', body)
        self.assertIn(f'https://blog.example.com/articles/{self.published.id}', body)
        self.assertNotIn(f'https://blog.example.com/articles/{self.draft.id}', body)
        self.assertIn('<lastmod>2024-04-03</lastmod>', body)

    def test_robots_points_to_sitemap(self):
        response = self.client.get('/robots.txt')
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/plain', response['Content-Type'])
        body = response.content.decode()
        self.assertIn('Disallow: /manager/', body)
        self.assertIn('Sitemap: https://blog.example.com/sitemap.xml', body)
