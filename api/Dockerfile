FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir \
    flask==3.0.0 \
    flask-cors==4.0.0 \
    psycopg2-binary==2.9.9 \
    kafka-python==2.0.2 \
    elasticsearch==8.11.0 \
    prometheus-client==0.19.0 \
    aiohttp==3.9.1 \
    requests==2.31.0

COPY app.py .

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

CMD ["python", "app.py"]
