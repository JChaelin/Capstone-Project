FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV PYTHONPATH=/app

WORKDIR /app

COPY . /app
RUN pip install --upgrade pip && pip install -r WorkServer/requirements.txt

# Playwright + 브라우저
RUN apt-get update && apt-get install -y wget gnupg curl libnss3 libxss1 libasound2 \
    && pip install playwright && playwright install --with-deps

# docker-compose.yml의 celery_worker:
CMD ["celery", "-A", "WorkServer.tasks", "worker", "--loglevel=info", "--workdir=/app"]


