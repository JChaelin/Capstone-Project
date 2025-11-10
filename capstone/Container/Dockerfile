FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app

COPY . /app
RUN pip install --upgrade pip && pip install -r Container/requirements.txt

CMD ["python", "-m", "Container.container_pool_manager"]

