import os

bind = "0.0.0.0:9000"  # 绑定ip和端口号
workers = int(os.getenv("GUNICORN_WORKERS", "2"))  # 进程数
worker_class = "gevent"
worker_connections = 2048
max_requests = 2000
max_requests_jitter = 200
access_log_format = '%(t)s %(p)s %(h)s "%(r)s" %(s)s %(L)s %(b)s %(f)s" "%(a)s"'  # 设置gunicorn访问日志格式，错误日志无法设置
accesslog = "-"  # 输出到容器标准输出，由 Docker 日志驱动管理
errorlog = "-"  # 输出到容器标准错误
pidfile = "/tmp/gunicorn.pid"
timeout = 300  # 5分钟超时，上传文件超时问题
backlog = 10240
limit_request_fields = 32768  # 最大值32768, 头的key个数
limit_request_field_size = 8190  # 单个请求头大小，单位字节；gunicorn 默认值
