import json
import random
import hashlib
from collections import OrderedDict
from datetime import date
from django.core.cache import cache
from django.db.models import Count, Q, Sum
from article.models import (
    Tag,
    Music,
    Article,
    Classification,
    Links,
    CarouselImg,
    Comments,
)
from article.constants import BlogStatus, EditorKind
from article.sanitize import clean_html

CACHE_TIME = 600  # second
# 后台改数据时会主动删缓存；这里再加过期时间，避免漏删后一直脏读。
CACHE_TTL = 3600


def cache_get(key):
    """旧缓存可能是无法反序列化的对象，读失败时当作未命中。"""
    try:
        return cache.get(key)
    except Exception:
        cache.delete(key)
        return None


def clear_cache(*keys):
    for key in keys:
        if hasattr(cache, "delete_pattern"):
            cache.delete_pattern(key)
        else:
            cache.delete(key)


def clear_article_caches():
    clear_cache(
        "tmp_archive",
        "tmp_new_post",
        "tmp_date_list",
        "tmp_classification",
        "tmp_tags",
        "tmp_site_stats",
    )


def _id_list(value):
    return isinstance(value, list) and all(isinstance(item, int) for item in value)


def _load_by_ids(model, ids, related=(), fields=()):
    queryset = model.objects.filter(id__in=ids)
    if related:
        queryset = queryset.select_related(*related)
    if fields:
        queryset = queryset.only(*fields)
    rows = {item.id: item for item in queryset}
    return [rows[item_id] for item_id in ids if item_id in rows]


def get_tags_and_musics(tag_key, music_key):
    color_array = [
        "0",
        "1",
        "2",
        "3",
        "4",
        "5",
        "6",
        "7",
        "8",
        "9",
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
    ]
    cached_tags = cache_get(tag_key)
    if isinstance(cached_tags, list) and (
        not cached_tags or isinstance(cached_tags[0], dict)
    ):
        tag_list = cached_tags
    else:
        tag_list = [
            {"name": tag.name, "color": "#" + "".join(random.sample(color_array, 6))}
            for tag in Tag.objects.all()
        ]
        random.shuffle(tag_list)
        if tag_list:
            cache.set(tag_key, tag_list, CACHE_TTL)

    cached_music = cache_get(music_key)
    if cached_music:
        # 旧缓存可能是 json 字符串，新缓存直接存列表。
        music_list = (
            json.loads(cached_music) if isinstance(cached_music, str) else cached_music
        )
    else:
        music_list = [
            {
                "name": item.name,
                "url": item.url,
                "cover": item.cover,
                "artist": item.artist,
                "lrc": item.lrc,
            }
            for item in Music.objects.all()
        ]
        if music_list:
            random.shuffle(music_list)
            music_list = music_list[:3]
            cache.set(music_key, music_list, CACHE_TIME)

    return tag_list, music_list


def get_popular_top10_blogs(key):
    cached = cache_get(key)
    fields = ("id", "title", "publish_time", "count")
    if _id_list(cached):
        return _load_by_ids(Article, cached, fields=fields)
    ids = list(
        Article.objects.filter(status=BlogStatus.PUBLISHED)
        .order_by("-count")
        .values_list("id", flat=True)[:8]
    )
    if ids:
        cache.set(key, ids, 24 * 3600)
    return _load_by_ids(Article, ids, fields=fields)


def get_classifications(key):
    cached = cache_get(key)
    if isinstance(cached, list) and (
        not cached
        or (isinstance(cached[0], (list, tuple)) and isinstance(cached[0][0], int))
    ):
        rows = cached
    else:
        rows = [
            [item.id, item.article_count]
            for item in Classification.objects.annotate(
                article_count=Count(
                    "article", filter=Q(article__status=BlogStatus.PUBLISHED)
                )
            )
        ]
        if rows:
            cache.set(key, rows, CACHE_TTL)
    names = {
        item.id: item
        for item in Classification.objects.filter(id__in=[row[0] for row in rows])
    }
    return [[names[item_id], count] for item_id, count in rows if item_id in names]


def get_date_list(key):
    cached = cache_get(key)
    if isinstance(cached, list):
        return cached
    date_list = Article.date_list.get_article_by_date()
    if date_list:
        cache.set(key, date_list, 24 * 3600)
    return date_list


def get_archieve(key):
    cached = cache_get(key)
    archive_fields = ("id", "title", "publish_time", "count")
    if isinstance(cached, list) and (
        not cached or isinstance(cached[0], (list, tuple))
    ):
        ids = [article_id for _, _, month_ids in cached for article_id in month_ids]
        rows = {
            article.id: article
            for article in _load_by_ids(Article, ids, fields=archive_fields)
        }
        archive = OrderedDict()
        for year, month, month_ids in cached:
            archive[date(year, month, 1)] = [
                rows[article_id] for article_id in month_ids if article_id in rows
            ]
        return archive
    archive = Article.date_list.get_article_by_archive()
    payload = [
        [month.year, month.month, [article.id for article in articles]]
        for month, articles in archive.items()
    ]
    if payload:
        cache.set(key, payload, 24 * 3600)
    return archive


def get_links(key):
    cached = cache_get(key)
    if isinstance(cached, list) and (not cached or isinstance(cached[0], dict)):
        return cached
    links = list(Links.objects.all().values("name", "link", "avatar", "desc"))
    if links:
        cache.set(key, links, CACHE_TTL)
    return links


def get_carousel_imgs(key, img_type):
    cached = cache_get(key)
    if isinstance(cached, list) and (not cached or isinstance(cached[0], dict)):
        return cached
    images = list(
        CarouselImg.objects.filter(img_type=img_type)
        .order_by("-weights", "id")
        .values("link", "path", "description")
    )
    if images:
        cache.set(key, images, CACHE_TTL)
    return images


def get_site_stats():
    cached = cache_get("tmp_site_stats")
    if isinstance(cached, dict):
        return cached
    stats = Article.objects.filter(status=BlogStatus.PUBLISHED).aggregate(
        blog_count=Count("id", distinct=True),
        read_count=Sum("count"),
        tags_count=Count("tags", distinct=True),
    )
    cache.set("tmp_site_stats", stats, CACHE_TTL)
    return stats


def get_rendered_article(article):
    """缓存文章渲染后的 HTML，文章更新时间变化后自动失效。"""
    key = f"tmp_article_html:{article.id}:{int(article.last_update.timestamp())}"
    cached = cache_get(key)
    if isinstance(cached, dict) and "content" in cached:
        return cached.get("content") or "", cached.get("toc") or ""
    toc = ""
    if article.editor == EditorKind.Markdown:
        import markdown

        md = markdown.Markdown(
            extensions=[
                "markdown.extensions.extra",
                "markdown.extensions.codehilite",
                "markdown.extensions.toc",
                "markdown.extensions.tables",
            ]
        )
        content = clean_html(md.convert(article.content or ""))
        toc = clean_html(md.toc)
    else:
        content = clean_html(article.content)
    cache.set(key, {"content": content, "toc": toc}, CACHE_TTL)
    return content, toc


def gravatar_url(email, size=40):
    styles = ["identicon", "monsterid", "wavatar"]
    hash_email = hashlib.md5(email.lower().encode("utf-8")).hexdigest()
    return f"https://www.gravatar.com/avatar/{hash_email}?s={size}&d={random.choice(styles)}"
