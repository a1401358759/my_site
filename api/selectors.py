from django.db.models import Count, Q, Sum
from django.db.models.functions import Length, Substr

from article.constants import BlogStatus
from article.models import Article, Classification, Links, Tag
from utils.paginator import paginate


def build_article_queryset(
    keyword="",
    tag="",
    classification="",
    year=None,
    month=None,
    excerpt_only=False,
    include_tags=True,
):
    query = Q(status=BlogStatus.PUBLISHED)
    needs_distinct = False
    if keyword:
        query &= (
            Q(title__icontains=keyword)
            | Q(classification__name__icontains=keyword)
            | Q(tags__name__icontains=keyword)
        )
        needs_distinct = True
    if tag:
        query &= Q(tags__name=tag)
        needs_distinct = True
    if classification:
        query &= Q(classification__name=classification)
    if year:
        query &= Q(publish_time__year=year)
    if month:
        query &= Q(publish_time__month=month)
    queryset = Article.objects.select_related("author", "classification").filter(query)
    if include_tags:
        queryset = queryset.prefetch_related("tags")
    queryset = queryset.annotate(content_chars=Length("content"))
    if excerpt_only:
        queryset = queryset.defer("content").annotate(excerpt=Substr("content", 1, 800))
    if needs_distinct:
        queryset = queryset.distinct()
    return queryset.order_by("-publish_time")


def paginate_articles(article_queryset, page_num, page_size):
    blogs, total = paginate(article_queryset, page_num, page_size, page_list=False)
    if total == 0:
        return [], 0, 0
    return list(blogs.object_list), total, blogs.paginator.num_pages


def popular_articles(limit=6):
    rows = (
        Article.objects.filter(status=BlogStatus.PUBLISHED)
        .order_by("-count", "-publish_time")
        .values("id", "title", "count", "publish_time")[:limit]
    )
    return [
        {
            "blog_id": row["id"],
            "title": row["title"],
            "count": row["count"],
            "publish_time": row["publish_time"].strftime("%Y-%m-%d"),
        }
        for row in rows
    ]


def classification_list_data():
    return list(
        Classification.objects.annotate(
            article_count=Count(
                "article", filter=Q(article__status=BlogStatus.PUBLISHED), distinct=True
            )
        )
        .values("id", "name", "article_count")
        .order_by("-article_count", "id")
    )


def tag_list_data():
    return list(
        Tag.objects.annotate(
            article_count=Count(
                "article", filter=Q(article__status=BlogStatus.PUBLISHED), distinct=True
            )
        )
        .filter(article_count__gt=0)
        .values("id", "name", "article_count")
        .order_by("-article_count", "id")
    )


def site_stats_data():
    stats = Article.objects.filter(status=BlogStatus.PUBLISHED).aggregate(
        article_count=Count("id"),
        read_count=Sum("count"),
    )
    stats["read_count"] = stats.get("read_count") or 0
    return stats


def link_list_data():
    return list(
        Links.objects.order_by("-weights", "id").values(
            "id", "name", "link", "avatar", "desc", "email", "weights"
        )
    )


def get_related_articles(article, limit=4):
    tag_ids = {tag.id for tag in article.tags.all()}
    candidate_filter = Q(classification_id=article.classification_id)
    if tag_ids:
        candidate_filter |= Q(tags__id__in=tag_ids)

    base_queryset = (
        Article.objects.filter(status=BlogStatus.PUBLISHED)
        .select_related("author", "classification")
        .prefetch_related("tags")
        .defer("content")
        .annotate(excerpt=Substr("content", 1, 800))
    )

    candidates = base_queryset.filter(candidate_filter).exclude(id=article.id).distinct()

    def relevance_key(item):
        item_tag_ids = {tag.id for tag in item.tags.all()}
        shared_tags = len(item_tag_ids & tag_ids)
        same_classification = 1 if item.classification_id == article.classification_id else 0
        score = shared_tags * 3 + same_classification
        return (
            score,
            shared_tags,
            same_classification,
            item.publish_time,
            item.count or 0,
        )

    ranked = sorted(candidates, key=relevance_key, reverse=True)
    selected = ranked[:limit]
    if len(selected) < limit:
        excluded_ids = [article.id] + [item.id for item in selected]
        fallback = base_queryset.exclude(id__in=excluded_ids).order_by("-publish_time")[
            : limit - len(selected)
        ]
        selected.extend(list(fallback))
    return selected
