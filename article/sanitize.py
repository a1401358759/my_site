import re

import nh3

# 评论和正文都会按 HTML 输出。保留代码高亮用的 class，以及文章里实际用到的排版样式。
_TAGS = set(nh3.ALLOWED_TAGS) | {"section", "font"}
_ATTRIBUTES = {tag: set(attrs) for tag, attrs in nh3.ALLOWED_ATTRIBUTES.items()}
_ATTRIBUTES["*"] = {"class", "id", "style"}

# 这些属性来自现有文章。position 可以用来遮挡页面，不保留。
_STYLE_PROPS = {
    "background-color",
    "border",
    "border-radius",
    "box-sizing",
    "color",
    "font-family",
    "font-size",
    "font-stretch",
    "font-style",
    "font-variant",
    "font-variant-caps",
    "font-variant-ligatures",
    "font-variant-numeric",
    "font-weight",
    "height",
    "line-height",
    "margin",
    "margin-bottom",
    "margin-top",
    "max-width",
    "padding",
    "text-align",
    "text-decoration-line",
    "text-rendering",
    "vertical-align",
    "white-space",
    "width",
}
_UNSAFE_STYLE_VALUE = re.compile(
    r"url\s*\(|expression\s*\(|javascript:|@import|behavior\s*:|-moz-binding|[<>]",
    re.I,
)


def _clean_style(value):
    kept = []
    for part in (value or "").split(";"):
        if ":" not in part:
            continue
        name, raw = part.split(":", 1)
        name = name.strip().lower()
        raw = raw.strip()
        if name in _STYLE_PROPS and raw and not _UNSAFE_STYLE_VALUE.search(raw):
            kept.append(f"{name}:{raw}")
    return ";".join(kept) or None


def _attribute_filter(tag, attr, value):
    if attr == "style":
        return _clean_style(value)
    return value


def clean_html(value):
    if not value:
        return ""
    return nh3.clean(
        value,
        tags=_TAGS,
        attributes=_ATTRIBUTES,
        attribute_filter=_attribute_filter,
        filter_style_properties=_STYLE_PROPS,
    )
