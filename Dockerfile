FROM mcr.microsoft.com/playwright/python:v1.59.0-jammy

WORKDIR /app

RUN pip install --no-cache-dir crawl4ai

COPY app/ ./app/
COPY data/ ./data/

ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "app.tasks"]
