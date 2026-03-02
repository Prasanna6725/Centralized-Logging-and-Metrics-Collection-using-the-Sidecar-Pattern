# Testing Guide - Sidecar Pattern Application

This document provides comprehensive testing instructions to verify that all requirements have been met.

## Prerequisites

Before running tests, ensure you have:
- Docker Desktop installed and running
- Docker Compose v2 or later
- Python 3.7+ (for running test suite)
- curl or similar HTTP client for manual testing

## Quick Test (Automated)

### 1. Run the Automated Test Suite

```bash
python test_suite.py
```

This will:
- Verify Docker installation
- Validate file structure
- Check docker-compose.yml configuration
- Verify environment variables documentation
- If Docker is running:
  - Check all services health
  - Test all API endpoints
  - Validate metrics endpoints
  - Test logging pipeline
  - Verify metrics enrichment

## Manual Testing (Detailed)

### 1. Start the Application

```bash
docker-compose up -d
```

Expected output:
```
[+] Running 10/10
  ✔ Container log-aggregator              Started
  ✔ Container user-service                Started
  ✔ Container user-logging-sidecar        Started
  ✔ Container user-metrics-sidecar        Started
  ✔ Container product-service             Started
  ✔ Container product-logging-sidecar     Started
  ✔ Container product-metrics-sidecar     Started
  ✔ Container order-service               Started
  ✔ Container order-logging-sidecar       Started
  ✔ Container order-metrics-sidecar       Started
```

### 2. Verify Services Are Healthy

```bash
docker-compose ps
```

Expected output (all services should be "Up"):
```
CONTAINER ID   IMAGE                  COMMAND           STATUS                    PORTS
...            sidecar-user-service   python server.py  Up 1 minute (healthy)     3001/tcp
...            sidecar-product-...    python server.py  Up 1 minute (healthy)     3002/tcp
...            sidecar-order-service  python server.py  Up 1 minute (healthy)     3003/tcp
...            sidecar-log-aggr...    python server.py  Up 1 minute (healthy)     8080/tcp
```

Wait up to 3 minutes for all services to become healthy.

### 3. Test Requirement 1: Docker Compose Configuration

**Verify docker-compose.yml structure:**

```bash
# Check the file exists
cat docker-compose.yml | head -20

# Validate YAML syntax
docker-compose config > /dev/null && echo "Valid YAML"
```

**Check for required services:**

```bash
docker-compose config | grep "user-service\|product-service\|order-service\|log-aggregator"
```

**Verify health checks:**

```bash
docker-compose config | grep -A 3 "healthcheck"
```

Should show 4 health check blocks (one per app service + log-aggregator).

### 4. Test Requirement 2: Structured Logging

**Verify log file exists and has valid JSON:**

```bash
docker exec user-service cat /var/log/app/app.log
```

Expected output (one JSON object per line):
```json
{"level": "info", "message": "user-service started on port 3001", "timestamp": "2024-03-02T12:00:00.000000Z"}
{"level": "info", "message": "Health check received", "timestamp": "2024-03-02T12:00:05.123456Z"}
```

**Validate JSON format:**

```bash
docker exec user-service python -c "
import json
with open('/var/log/app/app.log', 'r') as f:
    for line in f:
        try:
            obj = json.loads(line)
            assert 'level' in obj
            assert 'message' in obj
            assert 'timestamp' in obj
        except:
            print(f'Invalid JSON: {line}')
            exit(1)
print('All logs are valid JSON')
"
```

### 5. Test Requirement 3: Shared Volumes

**Verify volumes exist:**

```bash
docker volume ls | grep -E "user_service_logs|product_service_logs|order_service_logs"
```

Should output 3 volume names.

**Verify mounts:**

```bash
docker inspect user-service | grep -A 5 "Mounts"
docker inspect user-logging-sidecar | grep -A 5 "Mounts"
```

Both should show the same volume mount at `/var/log/app`.

### 6. Test Requirement 4: Mock Log Aggregator

**Test POST /logs endpoint:**

```bash
curl -X POST http://localhost:8080/logs \
  -H "Content-Type: application/json" \
  -d '{
    "level": "info",
    "message": "Test log",
    "timestamp": "2024-03-02T12:00:00Z",
    "service_name": "test-service",
    "environment": "development"
  }'
```

Expected response: `202 Accepted`

**Test GET /logs endpoint:**

```bash
curl http://localhost:8080/logs
```

Expected response: Returns an array of up to 10 log objects

### 7. Test Requirement 5: Logging Sidecar

**Trigger a log-producing event:**

```bash
curl http://localhost:3001/users > /dev/null
```

**Wait 2 seconds for processing:**

```bash
sleep 2
```

**Check aggregated logs:**

```bash
curl http://localhost:8080/logs | python -m json.tool
```

Expected output: Recent logs with `service_name` and `environment` fields added:
```json
[
  {
    "level": "info",
    "message": "GET /users started",
    "timestamp": "2024-03-02T12:00:10.123456Z",
    "service_name": "user-service",
    "environment": "development"
  }
]
```

**View sidecar activity:**

```bash
docker logs user-logging-sidecar
```

Should show messages like: "Log sent successfully"

### 8. Test Requirement 6: Metrics Endpoints

**Test raw metrics from applications:**

```bash
curl http://localhost:3001/metrics
curl http://localhost:3002/metrics
curl http://localhost:3003/metrics
```

Expected output: Prometheus format with metrics like:
```
# HELP http_requests_total The total number of HTTP requests.
# TYPE http_requests_total counter
http_requests_total{method="GET"} 5
http_requests_total{method="POST"} 1
# HELP active_connections The number of active connections.
# TYPE active_connections gauge
active_connections 0
```

**Verify Content-Type header:**

```bash
curl -i http://localhost:3001/metrics | grep -i content-type
```

Should output: `content-type: text/plain`

### 9. Test Requirement 7: Metrics Sidecar

**Test enriched metrics from sidecars:**

```bash
curl http://localhost:9101/metrics  # user-service metrics
curl http://localhost:9102/metrics  # product-service metrics
curl http://localhost:9103/metrics  # order-service metrics
```

Expected output: Same metrics as raw, but with added labels:
```
http_requests_total{method="GET",service_name="user-service",environment="development"} 5
```

### 10. Test Requirement 8: Metrics Enrichment Labels

**Verify enriched labels:**

```bash
curl http://localhost:9101/metrics | grep -E "service_name|environment"
```

Expected output: Every metric should have these labels:
```
service_name="user-service"
environment="development"
```

### 11. Test Requirement 9: Application Code Agnosticism

**Check for forbidden dependencies:**

```bash
# Check user-service dependencies
docker exec user-service pip list | grep -i -E "fluentd|prometheus|opentelemetry|datadog"
```

Should return no results (no external observability SDKs in application).

**Verify application only writes logs and exposes metrics:**

```bash
docker exec user-service grep -r "requests\|fluentd\|prometheus\|opentelemetry\|datadog" --include="*.py" server.py
```

Should show no observability imports (only standard library imports).

### 12. Test Requirement 10: Environment Variables

**Verify .env.example file:**

```bash
cat .env.example
```

Should document:
- USER_SERVICE_PORT
- PRODUCT_SERVICE_PORT
- ORDER_SERVICE_PORT
- LOG_AGGREGATOR_PORT
- ENVIRONMENT
- Any other variables

**Verify no secrets in files:**

```bash
grep -r "password\|secret\|key\|token\|api" . --include="*.py" --include="*.yml" --include="*.env*" | grep -v "# " | grep -v ".git"
```

Should not contain any actual credentials.

## Integration Test

**Generate realistic load and verify entire pipeline:**

```bash
# Generate logs across all services
for i in {1..5}; do
  curl http://localhost:3001/users > /dev/null 2>&1
  curl http://localhost:3002/products > /dev/null 2>&1
  curl http://localhost:3003/orders > /dev/null 2>&1
  sleep 1
done

# Wait for sidecars to process
sleep 3

# Check aggregated logs
echo "=== Aggregated Logs ==="
curl http://localhost:8080/logs | python -m json.tool | tail -20

# Check metrics enrichment
echo -e "\n=== Enriched Metrics ==="
curl http://localhost:9101/metrics | head -15
```

## Cleanup

**Stop all services:**

```bash
docker-compose down
```

**Remove volumes (clear data):**

```bash
docker-compose down -v
```

**Clean up Docker images (optional):**

```bash
docker-compose down --rmi all
```

## Troubleshooting

### Services Not Starting

```bash
docker-compose logs
docker-compose logs user-service
```

### Health Check Failing

```bash
docker inspect --format='{{json .State.Health}}' user-service
```

### No Logs in Aggregator

```bash
# Check if app is writing logs
docker exec user-service cat /var/log/app/app.log

# Check sidecar logs
docker logs user-logging-sidecar

# Check if aggregator is accessible
docker exec user-logging-sidecar curl http://log-aggregator:8080/health
```

### Metrics Not Appearing

```bash
# Test raw metrics
curl http://localhost:3001/metrics

# Check sidecar logs
docker logs user-metrics-sidecar

# Verify network connectivity
docker exec user-metrics-sidecar curl http://user-service:3001/metrics
```

## Summary Checklist

- [ ] All 10 containers start and become healthy within 3 minutes
- [ ] Application logs are in JSON format at `/var/log/app/app.log`
- [ ] Shared volumes are properly mounted (read-only in sidecars)
- [ ] Log aggregator receives enriched logs via /logs endpoint
- [ ] Logging sidecars enrich logs with service_name and environment
- [ ] Applications expose Prometheus-compatible /metrics endpoints
- [ ] Metrics sidecars scrape and re-expose enriched metrics
- [ ] All enriched metrics include service_name and environment labels
- [ ] Application code has no external observability dependencies
- [ ] .env.example documents all environment variables

Once all items are checked, the implementation meets all requirements.
