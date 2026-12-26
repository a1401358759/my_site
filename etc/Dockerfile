FROM python:3.14.11-alpine AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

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
