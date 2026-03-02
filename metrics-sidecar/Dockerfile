FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir flask requests

COPY sidecar.py .

ENV SERVICE_NAME=unknown-service
ENV ENVIRONMENT=development
ENV APP_METRICS_URL=http://localhost:3001/metrics
ENV METRICS_SIDECAR_PORT=9100

EXPOSE 9100

CMD ["python", "sidecar.py"]
