from xml.sax.saxutils import escape as xml_escape

from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.http import require_GET

from article.constants import BlogStatus
from article.models import Article


@require_GET
def robots_txt(request):
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /manager/",
        "Disallow: /api/",
        "",
        f"Sitemap: {settings.SITE_URL}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain; charset=utf-8")


@require_GET
def sitemap_xml(request):
    site_url = settings.SITE_URL.rstrip("/")
    latest_article = (
        Article.objects.filter(status=BlogStatus.PUBLISHED)
        .order_by("-last_update")
        .only("last_update")
        .first()
    )
    latest_date = latest_article.last_update.date().isoformat() if latest_article else ""

    static_pages = [
        ("/", "daily", "1.0"),
        ("/archive", "weekly", "0.8"),
        ("/message", "monthly", "0.5"),
        ("/links", "monthly", "0.5"),
        ("/about", "monthly", "0.5"),
    ]

    urls = []
    for path, changefreq, priority in static_pages:
        lastmod = latest_date if path == "/" and latest_date else ""
        urls.append((f"{site_url}{path}", lastmod, changefreq, priority))

    articles = (
        Article.objects.filter(status=BlogStatus.PUBLISHED)
        .only("id", "last_update")
        .order_by("-publish_time")
    )
    for article in articles:
        urls.append(
            (
                f"{site_url}/articles/{article.id}",
                article.last_update.date().isoformat(),
                "monthly",
                "0.7",
            )
        )

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for loc, lastmod, changefreq, priority in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{xml_escape(loc)}</loc>")
        if lastmod:
            lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append(f"    <changefreq>{changefreq}</changefreq>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return HttpResponse("\n".join(lines) + "\n", content_type="application/xml; charset=utf-8")
