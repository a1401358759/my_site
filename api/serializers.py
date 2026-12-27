import re

from django.utils.html import strip_tags

from article.constants import EditorKind
from article.sanitize import clean_html


def plain_text_without_code(content, editor):
    content = content or ""
    if editor == EditorKind.RichText:
        html = clean_html(content)
        html = re.sub(r"<(pre|code|script|style)\b[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
        return " ".join(strip_tags(html).split())

    text = re.sub(r"```.*?(```|$)", " ", content, flags=re.S)
    text = re.sub(r"~~~.*?(~~~|$)", " ", text, flags=re.S)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.M)
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.M)
    text = re.sub(r"[>*_~#]", " ", text)
    return " ".join(text.split())


def estimate_read_minutes(content, editor):
    content = content or ""
    code_lines = 0
    if editor == EditorKind.RichText:
        html = clean_html(content)
        text = re.sub(r"<(pre|code)\b[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
        chars = len(re.sub(r"\s+", "", strip_tags(text)))
    else:
        blocks = re.findall(r"```.*?(?:```|$)", content, flags=re.S)
        for block in blocks:
            lines = [
                line for line in block.splitlines()[1:] if line.strip() and line.strip() != "```"
            ]
            code_lines += len(lines)
        text = re.sub(r"```.*?(```|$)", " ", content, flags=re.S)
        text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
        text = re.sub(r"[#*>`\-\[\]()!]", "", text)
        chars = len(re.sub(r"\s+", "", text))
    return max(1, round(chars / 400 + code_lines / 40))


def serialize_article_list_item(article, include_tags=True):
    content = getattr(article, "excerpt", None)
    if content is None:
        content = article.content or ""
    summary = plain_text_without_code(content, article.editor)
    if len(summary) > 110:
        summary = summary[:110].rstrip() + "…"
    read_minutes = getattr(article, "read_minutes", None)
    if read_minutes is None:
        content_chars = getattr(article, "content_chars", None)
        if content_chars is None:
            read_minutes = estimate_read_minutes(
                getattr(article, "content", "") or "", article.editor
            )
        else:
            read_minutes = max(1, round(content_chars / 400))
    row = {
        "blog_id": article.id,
        "title": article.title,
        "author": article.author.name,
        "classification": article.classification.name,
        "classification_id": article.classification_id,
        "summary": summary,
        "editor": article.editor,
        "publish_time": article.publish_time.strftime("%Y-%m-%d"),
        "last_update": article.last_update.strftime("%Y-%m-%d %H:%M"),
        "count": article.count,
        "read_minutes": read_minutes,
    }
    if include_tags:
        row["tags"] = [item.name for item in article.tags.all()]
    return row


def serialize_article_detail(article):
    return {
        "blog_id": article.id,
        "title": article.title,
        "author": {
            "name": article.author.name,
            "email": article.author.email,
            "website": article.author.website,
        },
        "classification": {
            "id": article.classification_id,
            "name": article.classification.name,
        },
        "tags": [{"id": item.id, "name": item.name} for item in article.tags.all()],
        "content": article.content
        if article.editor == EditorKind.Markdown
        else clean_html(article.content),
        "publish_time": article.publish_time.strftime("%Y-%m-%d %H:%M"),
        "last_update": article.last_update.strftime("%Y-%m-%d %H:%M"),
        "count": article.count,
        "editor": article.editor,
        "status": article.status,
        "read_minutes": estimate_read_minutes(article.content, article.editor),
    }


def serialize_nav_article(article):
    if not article:
        return None
    return {
        "blog_id": article.id,
        "title": article.title,
        "publish_time": article.publish_time.strftime("%Y-%m-%d"),
    }
