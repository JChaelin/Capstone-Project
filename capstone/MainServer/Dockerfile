FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

WORKDIR /app

# 코드 복사
COPY . /app

# pip 최신화 및 의존성 설치
RUN pip install --upgrade pip && pip install -r MainServer/requirements.txt

# Playwright + 브라우저 의존성 설치
RUN apt-get update && apt-get install -y \
    wget gnupg curl libnss3 libxss1 libasound2 \
    && pip install playwright \
    && playwright install --with-deps

# FastAPI 실행
CMD ["uvicorn", "MainServer.main:app", "--host", "0.0.0.0", "--port", "8000"]



