<h1 align="center">杨学峰博客 · my_site</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.14.11-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Django-6.1.4-092E20?logo=django&logoColor=white" alt="Django" />
  <img src="https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white" alt="MySQL" />
  <img src="https://img.shields.io/badge/Redis-8.6-DC382D?logo=redis&logoColor=white" alt="Redis" />
  <img src="https://img.shields.io/badge/Docker-amd64%20%7C%20arm64-2496ED?logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License" />
</p>

<p align="center">
  一个基于 Django 的个人博客系统，包含前台展示、自研管理后台、评论系统、异步任务，以及提供给 React 前端的 REST API。
</p>

---

## 📖 目录

- [项目介绍](#-项目介绍)
- [功能特性](#-功能特性)
- [技术栈](#-技术栈)
- [项目结构](#-项目结构)
- [快速开始](#-快速开始)
- [接口说明](#-接口说明)
- [测试与检查](#-测试与检查)
- [注意事项](#-注意事项)
- [捐赠与联系](#-捐赠与联系)

## 🚀 项目介绍

| 模块 | 说明 |
| --- | --- |
| 后端 | Python + Django |
| 前台 | Django 模板 + HTML + jQuery + Bootstrap |
| 管理后台 | 自写后台，支持文章、分类、标签、友链、音乐、轮播图、主人寄语、评论审核等管理 |
| 前端接口 | `/api/mysite/v1/*`，供独立 React 前端调用 |
| 数据库 | MySQL 8.4 + Redis 8 |
| 异步任务 | Celery + Redis + Supervisor |
| 对象存储 | 七牛云 |
| 部署 | Docker Compose（uv 构建）/ gunicorn + supervisor + nginx |

## ✨ 功能特性

- 🛠️ **自研管理后台**：不使用 Django admin，在线管理文章、友链、背景音乐、轮播图和主人寄语
- 🗂️ **归档与分类**：文章按年月、标签、分类归档，支持标题、标签、分类搜索
- 🏷️ **标签云**：标签随机配色和展示
- 💬 **站内评论**：支持 Markdown、表情、嵌套回复、本地 hash 头像、IP 归属地、HTML 过滤
- 🛡️ **评论防护与审核**：蜜罐字段、提交耗时校验、临时邮箱/重复评论拦截、敏感词与链接数规则、后台待审核队列
- 📧 **评论邮件通知**：待审核提醒博主、审核通过通知被回复者、回复通知、SMTP 失败日志和 Celery 重试
- 👀 **阅读统计**：文章阅读量统计，12 小时内同一 IP 只记录一次
- ✍️ **双编辑器**：后台支持 editor.md 和 wangEditor，代码使用 prism.js 高亮
- ⏰ **定时任务**：Celery + Redis + Supervisor 管理异步邮件和定时任务
- ☁️ **七牛云上传**：文章图片通过接口上传到七牛云，单文件不超过 5MB
- 📅 **过期提醒**：文章长时间未更新时在详情页提示
- 🔗 **友情链接**：友链随机排序
- 🧭 **相关文章推荐**：按共同标签、同分类、时间和阅读量加权推荐
- 🔍 **SEO**：动态 `sitemap.xml`、`robots.txt`、文章 URL 与最后更新时间
- ⚡ **Redis 缓存**：缓存使用 2 号库，Celery 使用 3、4 号库，后台修改数据时自动清理
- 🌐 **开放接口**：提供 `/api/mysite/v1/*` 接口，支持跨域白名单配置
- 🎀 **页面效果**：首页彩带漂浮效果（移动端自动关闭）

## 🧰 技术栈

<p>
  <img src="https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white" />
  <img src="https://img.shields.io/badge/Celery-5.7-37814A?logo=celery&logoColor=white" />
  <img src="https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&logoColor=white" />
  <img src="https://img.shields.io/badge/Redis-8.2-DC382D?logo=redis&logoColor=white" />
  <img src="https://img.shields.io/badge/nginx-1.25-009639?logo=nginx&logoColor=white" />
  <img src="https://img.shields.io/badge/jQuery-3.7-0769AD?logo=jquery&logoColor=white" />
  <img src="https://img.shields.io/badge/uv-0.14-DE5FE9?logo=uv&logoColor=white" />
  <img src="https://img.shields.io/badge/Ruff-0.17-D7FF64?logo=ruff&logoColor=black" />
</p>

## 📁 项目结构

```text
my_site/
├── api/                  # 前后端分离接口（v1）
│   ├── views/            # home / articles / comments / seo
│   ├── serializers.py    # 文章、评论、相关文章输出结构
│   ├── selectors.py      # 查询、筛选、相关文章推荐
│   └── tests/            # API 测试
├── article/              # 文章、分类、标签、评论、归档等核心业务
│   ├── views/            # 旧版页面、上传、评论接口
│   ├── caches.py         # 缓存读取、文章归档、统计辅助
│   ├── comments.py       # 评论提交、审核、通知
│   └── tests/            # 文章与评论测试
├── manager/              # 自研管理后台
│   ├── views/            # auth / blog / comments / links / taxonomy 等
│   └── tests/            # 后台测试
├── config/               # Celery、公共配置
├── my_site/              # Django 配置、路由、WSGI
│   ├── settings/         # base / dev / prod / test 多环境配置
│   └── urls.py
├── templates/            # 博客、管理后台、简历模板
├── static/               # 静态资源
├── utils/                # 扁平化公共工具（响应、分页、邮件、日志等）
├── etc/                  # Dockerfile、nginx 配置
├── pyproject.toml        # uv 依赖与 Ruff 配置
├── uv.lock               # uv 锁文件
├── docker-compose.yml    # 容器编排
├── gunicorn.py           # gunicorn 配置
├── supervisor.conf       # supervisor 配置
├── run.sh                # 容器启动脚本
└── .github/workflows/    # CI（Ruff + Django 测试）
```

## ⚡ 快速开始

### 方式一：Docker Compose（推荐）

1. 克隆项目并进入目录

```bash
git clone https://github.com/a1401358759/my_site.git
cd my_site
```

2. 创建环境变量文件

```bash
cp .env.example .env
```

需要填写的变量：

```env
DEBUG=False
DJANGO_SECRET_KEY=随便生成一个长随机字符串
MYSQL_USER=admin
MYSQL_PASSWORD=数据库应用用户密码
MYSQL_ROOT_PASSWORD=MySQL root 密码
REDIS_PORT=6379
QINIU_ACCESS_KEY=七牛 AccessKey
QINIU_SECRET_KEY=七牛 SecretKey
MAIL_PASSWORD=QQ 邮箱授权码
BAIDU_PUSH_TOKEN=百度推送 token，可为空
CORS_ALLOWED_ORIGINS=https://yangsihan.com,https://www.yangsihan.com,https://blog.yangsihan.com
```

- `DEBUG=False` 时必须设置 `DJANGO_SECRET_KEY`，否则服务不会启动
- `MYSQL_HOST` 默认是 `mysql`（compose 内部服务名），`REDIS_PORT` 填 `6379`
- `CORS_ALLOWED_ORIGINS` 填前端页面在浏览器中的来源（`协议://域名[:端口]`），多个用英文逗号分隔，不要带路径和末尾斜杠
- 本地开发如果直接跑 Django，`.env` 不会被自动读取，需要手动 `export` 这些变量

3. 启动服务

```bash
docker compose up -d --build
```

也可以直接用已经推送到阿里云镜像仓库的镜像：

- 应用镜像：`registry.cn-beijing.aliyuncs.com/yxf-blog/my_site:2.0.0`（支持 amd64 / arm64）
- MySQL：`mysql-lite:8.4` 使用 `etc/Dockerfile.mysql` 基于官方 `mysql:8.4` 精简构建（支持 amd64 / arm64），也已推送到 `registry.cn-beijing.aliyuncs.com/yxf-blog/mysql-lite:8.4.13`
- Redis：`redis:8.6.10-alpine3.23`

容器启动后 `run.sh` 会先等 MySQL 端口就绪，再执行 `manage.py migrate`，之后由 supervisor 启动 gunicorn 和 Celery。静态文件打包在应用镜像内，由 Django 提供。

如果数据库卷是从旧版 MySQL 8.0 升级过来的，旧账号可能是 `mysql_native_password`，需要进入 MySQL 改成 `caching_sha2_password`：

```sql
ALTER USER 'admin'@'%' IDENTIFIED WITH caching_sha2_password BY '你的应用用户密码';
ALTER USER 'root'@'%' IDENTIFIED WITH caching_sha2_password BY '你的root密码';
ALTER USER 'root'@'localhost' IDENTIFIED WITH caching_sha2_password BY '你的root密码';
FLUSH PRIVILEGES;
```

### 方式二：本地开发

1. 安装 Python 3.14 和 MySQL、Redis，并安装系统依赖（Ubuntu 示例）

```bash
sudo apt-get update
sudo apt-get install -y python3-pip default-libmysqlclient-dev pkg-config build-essential redis-server
```

2. 使用 uv 安装依赖

```bash
uv sync
```

3. 创建数据库

```sql
CREATE DATABASE `my_site` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
```

4. 配置环境变量（可以直接 export，或 `set -a; source .env; set +a`），然后迁移并启动

```bash
export DEBUG=True
export DJANGO_SECRET_KEY=your-long-random-secret-key
export MYSQL_HOST=127.0.0.1
export MYSQL_PORT=3306
export MYSQL_DATABASE=my_site
export MYSQL_USER=root
export MYSQL_PASSWORD=你的数据库密码
export REDIS_HOST=127.0.0.1
export REDIS_PORT=6379

uv run python manage.py migrate
uv run python manage.py runserver
```

启动后访问 `http://127.0.0.1:8000` 是博客首页，`http://127.0.0.1:8000/manager/` 是管理后台。

### 方式三：不用 Docker

安装 Nginx 和 supervisor，用 gunicorn 启动应用：

```bash
sudo apt-get install -y nginx supervisor
gunicorn my_site.wsgi -c gunicorn.py
supervisord -c supervisor.conf
```

把 `etc/blog.conf` 复制到 Nginx 配置目录，并按实际域名和证书路径修改。

## 🔌 接口说明

| 接口 | 说明 |
| --- | --- |
| `/api/mysite/v1/home/` | 首页文章分页、热门文章、分类列表、站点统计 |
| `/api/mysite/v1/meta/` | 归档/友链/关于/留言页元数据（热门、分类、标签、友链、统计） |
| `/api/mysite/v1/message/` | 留言板主人寄语 |
| `/api/mysite/v1/archive/` | 归档时间线 |
| `/api/mysite/v1/articles/<id>/` | 文章详情、上下篇、相关文章 |
| `/api/mysite/v1/comments/` | 评论列表与提交（支持蜜罐 `contact_confirm`、提交时间戳 `form_opened_at`、审核状态） |
| `/api/mysite/blog-list/` | 旧版文章列表接口 |
| `/api/mysite/get-banners/` | 旧版轮播图接口 |

## 📝 注意事项

1. 本文档可能尚有遗漏或者不当之处，如遇问题请自行处理或联系作者。
2. 七牛云、邮箱授权码、百度推送 token、`DJANGO_SECRET_KEY` 都通过环境变量配置，不要写进代码；`BAIDU_PUSH_TOKEN` 为空时跳过推送。
3. 登录会话也存在 Redis 缓存库中，清空 Redis 后管理后台需要重新登录。
4. 上传图片接口限制单文件不大于 5MB。
5. 评论命中敏感词、链接数规则或进入待审核状态时不会立即展示，需要在 `/manager/comment-list/` 审核通过。
6. 前端跨域来源通过 `CORS_ALLOWED_ORIGINS` 配置，同时后端会自动把 `SITE_URL` 对应来源加入允许列表。

## 🧪 测试与检查

```bash
uv run ruff check .
uv run ruff format --check .
uv run python manage.py test
```

- 测试默认自动使用 `my_site.settings.test`（SQLite + 本地内存缓存）
- 本地开发使用 `my_site.settings.dev`，生产 `DEBUG=False` 时自动使用 `my_site.settings.prod`
- 当前共 47 个测试，覆盖 API、文章/评论、后台管理、SEO、CORS、静态资源和公共工具
- 可用 `.pre-commit-config.yaml` 启用提交前 Ruff 检查

## 💰 捐赠与联系

如果您觉得本项目对您有些许帮助，感谢您的捐赠

![微信](https://img.yangsihan.com/2019_02_11_1709097461.png) ![支付宝](https://img.yangsihan.com/2019_02_11_1710581136.png)

- 📧 邮箱：13552974161@163.com
- 🐧 QQ：1401358759
- 🌐 博客：[www.yangsihan.com](http://www.yangsihan.com)

## 🙏 致谢

开发工具由 [JetBrains <img src="https://img.yangsihan.com/jetbrains-variant-3.png" height="30px" width="30px">](https://www.jetbrains.com/?from=my_site) 赞助。
