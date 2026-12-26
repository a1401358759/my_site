FROM python:3.14.11-alpine AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# 使用国内 Alpine 镜像源
RUN sed -i -E 's#https://(cdn|dl-cdn)\.alpinelinux\.org/(alpine/)?#https://mirrors.aliyun.com/alpine/#g' /etc/apk/repositories

FROM base AS builder

RUN apk add --no-cache build-base pkgconf mariadb-dev

COPY requirements.txt .
RUN pip wheel --wheel-dir /wheels -r requirements.txt

FROM base

RUN apk add --no-cache mariadb-connector-c

COPY requirements.txt .
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    pip install --no-index --no-compile --find-links=/wheels -r requirements.txt

COPY . /app/
RUN chmod +x /app/run.sh

EXPOSE 9000

CMD ["sh", "/app/run.sh"]
