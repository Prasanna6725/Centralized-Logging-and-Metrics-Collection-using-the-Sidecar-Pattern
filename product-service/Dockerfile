FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir flask

COPY server.py .

ENV PRODUCT_SERVICE_PORT=3002
ENV SERVICE_NAME=product-service

EXPOSE 3002

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:3002/health').read()" || exit 1

CMD ["python", "server.py"]
