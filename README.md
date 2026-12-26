> 当前项目所使用环境：Python 3.14.11，Django 6.1.4

# 项目介绍

##### 1. 后端语言：Python + Django
##### 2. 前端：Django 模板 + HTML + jQuery + Bootstrap，另提供 `/api/mysite/v1/*` 接口给 React 前端使用
##### 3. 数据库：MySQL 8.4 + Redis 8

# 实现功能

##### 1. 未使用 Django-admin，自己手写的管理后台，用于文章、友链、背景音乐、轮播图等的在线管理
##### 2. 实现文章按年月、标签和分类归档，支持按标题、标签、分类搜索
##### 3. 实现文章标签云功能
##### 4. 使用站内评论，支持 Markdown、表情、回复、邮件通知和 HTML 过滤
##### 5. 实现文章阅读量统计，12 小时内连续访问的 IP 只记录一次
##### 6. 后台使用 editor.md 和 wangEditor，文章代码使用 prism.js 高亮
##### 7. Celery + Redis + Supervisor 进行异步任务和定时任务的启动和进程管理
##### 8. 接入[七牛云存储](https://www.qiniu.com/)，文章图片通过接口上传，单文件不超过 5MB
##### 9. 添加过期提醒，文章长时间未更新在详情页提示
##### 10. 友情链接随机排序，首页支持彩带效果（移动端关闭）
##### 11. 数据缓存到 Redis（缓存使用 2 号库，Celery 使用 3、4 号库），后台修改数据时自动清理
##### 12. 提供 `/api/mysite/v1/*` 接口，支持跨域白名单配置

# 项目部署

## 方式一：Docker Compose

1. 在服务器上克隆项目

```bash
git clone https://github.com/a1401358759/my_site.git
cd my_site
```

2. 配置环境变量，创建 `.env` 并填写：

```bash
cp .env.example .env
```

主要变量：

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
CORS_ALLOWED_ORIGINS=https://yangsihan.com,https://www.yangsihan.com
```

- `DEBUG=False` 时必须设置 `DJANGO_SECRET_KEY`，否则服务不会启动
- `MYSQL_HOST` 默认是 `mysql`（compose 内部服务名），`REDIS_PORT` 填 `6379`
- `CORS_ALLOWED_ORIGINS` 填前端页面在浏览器中的来源（`协议://域名[:端口]`），多个用英文逗号分隔，不要带路径和末尾斜杠
- 本地开发如果直接跑 Django，`.env` 不会被自动读取，需要手动 `export` 这些变量

3. 启动服务

```bash
docker compose up -d --build
```

也可以用已经推送到阿里云镜像仓库的镜像：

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

## 方式二：本地开发

1. 安装 Python 3.14 和 MySQL、Redis，并安装系统依赖（Ubuntu 示例）

```bash
sudo apt-get update
sudo apt-get install -y python3-pip default-libmysqlclient-dev pkg-config build-essential redis-server
```

2. 安装 Python 依赖

```bash
pip3 install -r requirements.txt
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

python3 manage.py migrate
python3 manage.py runserver
```

启动后访问 `http://127.0.0.1:8000` 是博客首页，`http://127.0.0.1:8000/manager/` 是管理后台。

## 方式三：不用 Docker

安装 Nginx 和 supervisor，用 gunicorn 启动应用：

```bash
sudo apt-get install -y nginx supervisor
gunicorn my_site.wsgi -c gunicorn.py
supervisord -c supervisor.conf
```

把 `etc/blog.conf` 复制到 Nginx 配置目录，并按实际域名和证书路径修改。

# 接口说明

- `/api/mysite/v1/home/`：首页文章分页、分类、标签、归档、轮播、友链、统计
- `/api/mysite/v1/archive/`：归档时间线
- `/api/mysite/v1/articles/<id>/`：文章详情、上下篇、相关文章
- `/api/mysite/v1/comments/`：评论列表与提交
- `/api/mysite/blog-list/`、`/api/mysite/get-banners/`：旧版接口

# 注意事项

1. 本文档可能尚有遗漏或者不当之处，如遇问题请自行处理或联系作者。
2. 七牛云、邮箱授权码、百度推送 token、`DJANGO_SECRET_KEY` 都通过环境变量配置，不要写进代码；`BAIDU_PUSH_TOKEN` 为空时跳过推送。
3. 登录会话也存在 Redis 缓存库中，清空 Redis 后管理后台需要重新登录。
4. 上传图片接口限制单文件不大于 5MB。

# 捐赠

如果您觉得本项目对您有些许帮助，感谢您的捐赠

![微信](https://img.yangsihan.com/2019_02_11_1709097461.png)![支付宝](https://img.yangsihan.com/2019_02_11_1710581136.png)

# 联系我

1. 邮箱：13552974161@163.com
2. QQ: 1401358759

**本人博客地址:** [我的博客](http://www.yangsihan.com)

# 致谢
开发工具由 [JetBrains <img src="https://img.yangsihan.com/jetbrains-variant-3.png" height="30px" width="30px">](https://www.jetbrains.com/?from=my_site)赞助的 Pycharm
