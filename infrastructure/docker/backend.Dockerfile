# Django API and Celery worker. Context: ./backend. Production passes REQUIREMENTS=base.
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements/ requirements/
ARG REQUIREMENTS=development
RUN pip install --no-cache-dir -r requirements/$REQUIREMENTS.txt
COPY . .
RUN useradd --system app && mkdir -p /data/private /data/public && chown -R app /data
USER app
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
