FROM python:3.14.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Debian 新旧版本分别使用 sources.list 和 debian.sources
RUN for f in /etc/apt/sources.list /etc/apt/sources.list.d/debian.sources; do \
      if [ -f "$f" ]; then \
        sed -i 's@deb.debian.org@mirrors.tuna.tsinghua.edu.cn@g; s@security.debian.org@mirrors.tuna.tsinghua.edu.cn@g' "$f"; \
      fi; \
    done

WORKDIR /app

FROM base AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    pkg-config \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip wheel --wheel-dir /wheels -r requirements.txt

FROM base

RUN apt-get update && apt-get install -y --no-install-recommends \
    libmariadb3 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    pip install --no-index --no-compile --find-links=/wheels -r requirements.txt \
    && rm -rf /usr/local/lib/python3.14/site-packages/django/contrib/admin \
       /usr/local/lib/python3.14/site-packages/django/contrib/admindocs \
       /usr/local/lib/python3.14/site-packages/django/contrib/flatpages \
       /usr/local/lib/python3.14/site-packages/django/contrib/gis \
       /usr/local/lib/python3.14/site-packages/django/contrib/humanize \
       /usr/local/lib/python3.14/site-packages/django/contrib/postgres \
       /usr/local/lib/python3.14/site-packages/django/contrib/redirects \
       /usr/local/lib/python3.14/site-packages/zope/interface/tests \
       /usr/local/lib/python3.14/site-packages/gevent/tests \
       /usr/local/lib/python3.14/site-packages/certifi/tests \
       /usr/local/lib/python3.14/site-packages/supervisor/tests \
       /usr/local/lib/python3.14/site-packages/greenlet/tests \
       /usr/local/bin/django-admin \
    && find /usr/local/lib/python3.14/site-packages/django/conf/locale -mindepth 1 -maxdepth 1 -type d \
       ! -name zh_Hans ! -name en -exec rm -rf {} +

COPY . /app/
RUN chmod +x /app/run.sh

EXPOSE 9000

CMD ["sh", "/app/run.sh"]
