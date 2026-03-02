FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir flask

COPY server.py .

ENV ORDER_SERVICE_PORT=3003
ENV SERVICE_NAME=order-service

EXPOSE 3003

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:3003/health').read()" || exit 1

CMD ["python", "server.py"]
