#!/bin/sh

# 等 MySQL 端口就绪后再迁移，避免容器刚启动时的连接报错
attempt=0
until python3 -c "import os, socket, sys; s = socket.socket(); s.settimeout(2); sys.exit(0 if s.connect_ex((os.getenv('MYSQL_HOST', 'localhost'), int(os.getenv('MYSQL_PORT', '3306')))) == 0 else 1)"
do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 60 ]; then
        echo "MySQL 未就绪，退出"
        exit 1
    fi
    echo "等待 MySQL 启动..."
    sleep 2
done

python3 manage.py migrate && supervisord -n -c supervisor.conf
