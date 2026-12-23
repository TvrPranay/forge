# Development image. Build context: ./ai-agent
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements/ requirements/
RUN pip install --no-cache-dir -r requirements/base.txt
COPY . .
RUN useradd --system app
USER app
EXPOSE 8100
HEALTHCHECK --interval=15s --timeout=3s --retries=5 CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8100/health',timeout=2)"
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8100"]
