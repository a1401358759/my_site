from django.contrib.staticfiles import views as static_views
from django.urls import include, path, re_path

from api.views import robots_txt, sitemap_xml
from article import views

urlpatterns = [
    path("manager/", include("manager.urls")),
    path("api/mysite/", include("api.urls")),
    path("sitemap.xml", sitemap_xml, name="sitemap"),
    path("robots.txt", robots_txt, name="robots"),
    path("", views.home, name="home"),  # 主页
    path("about/", views.about, name="about"),  # 关于我
    path("message/", views.message, name="message"),  # 留言
    path("links/", views.links, name="links"),  # 友情链接
    path("archive/", views.archive, name="archive"),  # 归档
    path("search/", views.blog_search, name="search"),  # 按文章标题搜索
    path(
        "article/<int:year>/<int:month>/<int:day>/<int:id>/",
        views.detail,
        name="detail",
    ),  # 每篇文章
    path("article/<int:year>/<int:month>/", views.archive_month, name="archive_month"),  # 按月归档
    path(
        "articleClassfi/<str:classfi>/", views.classfiDetail, name="classfiDetail"
    ),  # 每个分类页下面的文章
    path("articleTag/<str:tag>/", views.tagDetail, name="tagDetail"),  # 每个标签页下面的文章
    path("love/", views.love),
    path("my-resume/", views.my_resume, name="my_resume"),  # 简历
    path("upload/", views.upload_file, name="upload_file"),
    path("upload-rich/", views.upload_rich_file, name="upload_rich_file"),
    path("add-comments/", views.add_comments_view, name="add_comments"),
    path("get-comments/", views.get_comments_view, name="get_comments"),
    # 静态文件在镜像里，生产环境由 Django 从 STATIC_ROOT 提供
    re_path(r"^static/(?P<path>.*)$", static_views.serve, {"insecure": True}),
]

handler404 = views.page_not_found
