FROM python:3.14.11-alpine AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# 使用国内 Alpine 镜像源
RUN sed -i -E 's#https://(cdn|dl-cdn)\.alpinelinux\.org/(alpine/)?#https://mirrors.aliyun.com/alpine/#g' /etc/apk/repositories

FROM base AS builder

RUN apk add --no-cache build-base pkgconf mariadb-dev \
    && pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple uv==0.14.0

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM base

RUN apk add --no-cache mariadb-connector-c

COPY --from=builder /app/.venv /app/.venv
COPY . /app/
RUN chmod +x /app/run.sh

EXPOSE 9000

CMD ["sh", "/app/run.sh"]
