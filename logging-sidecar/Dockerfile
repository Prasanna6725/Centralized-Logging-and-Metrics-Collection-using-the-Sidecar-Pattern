FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir requests

COPY sidecar.py .

ENV SERVICE_NAME=unknown-service
ENV ENVIRONMENT=development
ENV LOG_AGGREGATOR_URL=http://log-aggregator:8080/logs

CMD ["python", "sidecar.py"]
