FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir flask==3.0.0 prometheus-client==0.19.0

RUN mkdir -p /var/log/services

COPY app.py .

EXPOSE 8081

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8081/health || exit 1

CMD ["python", "app.py"]
