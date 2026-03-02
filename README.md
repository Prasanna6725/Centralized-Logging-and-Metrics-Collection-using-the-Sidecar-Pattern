# Centralized Logging and Metrics Collection using the Sidecar Pattern in Docker

This project demonstrates the sidecar pattern in microservices architecture, where each application service is accompanied by logging and metrics sidecars that handle cross-cutting concerns independently from the application logic.

## Architecture Overview

The system consists of:

### Application Services
- **user-service**: Manages user data (Port 3001)
- **product-service**: Manages product catalog (Port 3002)
- **order-service**: Manages orders (Port 3003)

### Sidecar Services
Each application service has two accompanying sidecars:

1. **Logging Sidecar**: 
   - Tails the application's log file
   - Enriches logs with service metadata (service_name, environment)
   - Forwards enriched logs to the central log aggregator
   - Communicates with the app via shared volumes

2. **Metrics Sidecar**:
   - Periodically scrapes the application's /metrics endpoint
   - Enriches metrics with service labels (service_name, environment)
   - Exposes enriched metrics on a dedicated port
   - Communicates with the app via HTTP (localhost)

### Central Services
- **log-aggregator**: Collects and aggregates logs from all sidecars

## Prerequisites

- Docker (v20.10 or later)
- Docker Compose (v2.0 or later)
- No additional dependencies needed (all containerized)

## Project Structure

```
.
├── docker-compose.yml         # Orchestrates all services
├── .env.example               # Environment variables template
├── README.md                  # This file
├── user-service/
│   ├── Dockerfile
│   └── server.py
├── product-service/
│   ├── Dockerfile
│   └── server.py
├── order-service/
│   ├── Dockerfile
│   └── server.py
├── logging-sidecar/
│   ├── Dockerfile
│   └── sidecar.py
├── metrics-sidecar/
│   ├── Dockerfile
│   └── sidecar.py
└── log-aggregator/
    ├── Dockerfile
    └── server.py
```

## Quick Start

### 1. Clone/Download the Repository

```bash
cd "d:\Projects\Centralized Logging and Metrics Collection using the Sidecar Pattern in Docker"
```

### 2. Build and Start All Services

```bash
docker-compose up -d
```

This command will:
- Build all Docker images
- Start all 10 containers (3 apps + 3 logging sidecars + 3 metrics sidecars + 1 aggregator)
- Set up shared volumes and networks
- Perform health checks

### 3. Verify All Services Are Running

```bash
docker-compose ps
```

You should see all containers with status "Up" and healthy.

### 4. Wait for Health Checks

All services include health checks. Wait 1-2 minutes for all services to become healthy:

```bash
docker-compose ps --filter "health=healthy"
```

## Testing the Application

### Health Check Endpoints

Test that all services are healthy:

```bash
# User Service
curl http://localhost:3001/health

# Product Service
curl http://localhost:3002/health

# Order Service
curl http://localhost:3003/health

# Log Aggregator
curl http://localhost:8080/health
```

Expected response:
```json
{"status": "healthy", "service": "user-service"}
```

### Application Endpoints

#### User Service
```bash
# Get all users
curl http://localhost:3001/users

# Get specific user
curl http://localhost:3001/users/1

# Create new user
curl -X POST http://localhost:3001/users \
  -H "Content-Type: application/json" \
  -d '{"name": "John", "email": "john@example.com"}'
```

#### Product Service
```bash
# Get all products
curl http://localhost:3002/products

# Get specific product
curl http://localhost:3002/products/1

# Create new product
curl -X POST http://localhost:3002/products \
  -H "Content-Type: application/json" \
  -d '{"name": "Tablet", "price": 399.99}'
```

#### Order Service
```bash
# Get all orders
curl http://localhost:3003/orders

# Get specific order
curl http://localhost:3003/orders/1

# Create new order
curl -X POST http://localhost:3003/orders \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "product_id": 1, "quantity": 2, "total": 1999.98}'
```

### Metrics Endpoints

Each application exposes Prometheus-compatible metrics:

```bash
# User Service Metrics (raw)
curl http://localhost:3001/metrics

# User Service Metrics (enriched by sidecar)
curl http://localhost:9101/metrics

# Product Service Metrics (enriched by sidecar)
curl http://localhost:9102/metrics

# Order Service Metrics (enriched by sidecar)
curl http://localhost:9103/metrics
```

Example metrics output:
```
# HELP http_requests_total The total number of HTTP requests.
# TYPE http_requests_total counter
http_requests_total{method="GET",service_name="user-service",environment="development"} 5
http_requests_total{method="POST",service_name="user-service",environment="development"} 1
# HELP active_connections The number of active connections.
# TYPE active_connections gauge
active_connections{service_name="user-service",environment="development"} 0
```

### Logging Pipeline

#### View Aggregated Logs

```bash
# Get last 10 logs from the aggregator
curl http://localhost:8080/logs
```

Example logs output:
```json
[
  {
    "level": "info",
    "message": "GET /users started",
    "timestamp": "2024-03-02T15:30:45.123456Z",
    "service_name": "user-service",
    "environment": "development"
  }
]
```

#### Generate Test Logs

Create logs by making requests to the services:

```bash
# Generate some logs
curl http://localhost:3001/users
curl -X POST http://localhost:3001/users -H "Content-Type: application/json" -d '{"name": "Test"}'
curl http://localhost:3002/products
curl http://localhost:3003/orders

# Check aggregated logs
curl http://localhost:8080/logs
```

#### View Raw Application Logs

```bash
# Check logs in the user-service container
docker exec user-service cat /var/log/app/app.log
```

Expected format:
```json
{"level": "info", "message": "GET /users started", "timestamp": "2024-03-02T15:30:45.123456Z"}
{"level": "info", "message": "Response status: 200", "timestamp": "2024-03-02T15:30:45.234567Z"}
```

### View Sidecar Logs

```bash
# View logging sidecar output
docker logs user-logging-sidecar

# View metrics sidecar output
docker logs user-metrics-sidecar
```

## Container Details

### Service Ports

| Service | Port | Type |
|---------|------|------|
| user-service | 3001 | Application |
| product-service | 3002 | Application |
| order-service | 3003 | Application |
| log-aggregator | 8080 | Central Service |
| user-metrics-sidecar | 9101 | Metrics |
| product-metrics-sidecar | 9102 | Metrics |
| order-metrics-sidecar | 9103 | Metrics |

### Volumes

Each application service uses a named volume for logs:
- `user_service_logs` → mounted at `/var/log/app`
- `product_service_logs` → mounted at `/var/log/app`
- `order_service_logs` → mounted at `/var/log/app`

Logging sidecars mount these volumes as **read-only** for security.

### Network

All containers communicate via the `app-network` bridge network:
- Services reference each other by container name (e.g., `http://user-service:3001`)
- No port mappings needed for inter-container communication

## Dependency Management

The docker-compose.yml ensures proper startup order:

1. **log-aggregator** starts first (no dependencies)
2. **Application services** start and perform health checks
3. **Logging sidecars** wait for their app's health check
4. **Metrics sidecars** wait for their app's health check

Use the `depends_on` clause with `condition: service_healthy` to ensure this ordering.

## Scaling Considerations

### Adding a New Service

To add a fourth service (e.g., `payment-service`):

1. Create directory: `payment-service/`
2. Create `payment-service/server.py` (copy and modify from user-service)
3. Create `payment-service/Dockerfile` (copy from user-service)
4. Add service definition to `docker-compose.yml`:
   ```yaml
   payment-service:
     build: ./payment-service
     ports:
       - "3004:3004"
     environment:
       - PAYMENT_SERVICE_PORT=3004
       - SERVICE_NAME=payment-service
     volumes:
       - payment_service_logs:/var/log/app
     healthcheck: [...]
     networks:
       - app-network

   payment-logging-sidecar:
     build: ./logging-sidecar
     environment:
       - SERVICE_NAME=payment-service
       - LOG_AGGREGATOR_URL=http://log-aggregator:8080/logs
     volumes:
       - payment_service_logs:/var/log/app:ro
     depends_on: [payment-service]
     networks:
       - app-network

   payment-metrics-sidecar:
     build: ./metrics-sidecar
     ports:
       - "9104:9100"
     environment:
       - SERVICE_NAME=payment-service
       - APP_METRICS_URL=http://payment-service:3004/metrics
     depends_on: [payment-service]
     networks:
       - app-network
   ```
5. Add volume: `payment_service_logs: {}`

## Troubleshooting

### Services Not Starting

Check logs:
```bash
docker-compose logs <service-name>
```

### Health Checks Failing

```bash
# Check health status
docker-compose ps

# View detailed health info
docker inspect <container-name> --format='{{json .State.Health}}'
```

### Logging Sidecar Not Sending Logs

1. Verify the app is writing logs:
   ```bash
   docker exec user-service cat /var/log/app/app.log
   ```

2. Check sidecar logs:
   ```bash
   docker logs user-logging-sidecar
   ```

3. Verify aggregator is accessible:
   ```bash
   docker exec user-logging-sidecar \
     python -c "import requests; print(requests.get('http://log-aggregator:8080/health'))"
   ```

### Metrics Not Appearing

1. Verify app metrics endpoint:
   ```bash
   curl http://localhost:3001/metrics
   ```

2. Check metrics sidecar logs:
   ```bash
   docker logs user-metrics-sidecar
   ```

## Architecture Principles

### Separation of Concerns

- **Application**: Writes logs to file, exposes raw metrics
- **Logging Sidecar**: Reads, enriches, and forwards logs
- **Metrics Sidecar**: Scrapes, enriches, and re-exposes metrics
- **Application code is completely agnostic** to external systems

### Benefits of the Sidecar Pattern

1. **Language Agnostic**: The same sidecar images work with any language
2. **Independent Lifecycle**: Sidecars can be updated without redeploying apps
3. **Resource Isolation**: Sidecars have their own containers and resources
4. **Security**: Logging sidecars mount volumes as read-only
5. **Scalability**: Easy to add new services without changing sidecar code

## Stopping and Cleaning Up

### Stop All Services

```bash
docker-compose down
```

### Remove All Volumes (Clear Data)

```bash
docker-compose down -v
```

### View Stopped Services

```bash
docker-compose ps -a
```

## Environment Variables

All environment variables are documented in `.env.example`. To customize:

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` with your settings

3. Services will automatically pick up variables from `.env`

## Logs Location

- **Inside containers**: `/var/log/app/app.log`
- **Docker volumes**: Managed by Docker (location varies by OS)
- **Aggregated logs**: Via `curl http://localhost:8080/logs`

## Performance Metrics

### Metrics Scrape Interval

The metrics sidecars scrape every 15 seconds. To modify:

Edit `metrics-sidecar/sidecar.py`, line with `time.sleep(15)`:
```python
time.sleep(15)  # Change this value
```

Then rebuild:
```bash
docker-compose build metrics-sidecar
docker-compose up -d
```

## Important Notes

1. **No Secrets in Code**: The `.env.example` contains only example values
2. **Production Readiness**: For production, add resource limits, persistent volumes, and proper error handling
3. **Monitoring**: For production, integrate with Prometheus, ELK stack, or other observability platforms
4. **Health Checks**: All services include health checks; adjust intervals as needed

## Example Use Cases

### Development Environment
```bash
docker-compose up
# All services run locally with visible logs and metrics
```

### Testing Pipeline
```bash
docker-compose up -d
# Run integration tests against the services
docker-compose down
```

### Kubernetes Port-Over
The YAML structure maps directly to Kubernetes Pods with sidecar pattern:
- Each service + sidecars = one Pod
- Named volumes = Kubernetes Volume
- Services communicate via DNS names

## Additional Resources

- [CNCF Sidecar Pattern](https://www.cncf.io/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Prometheus Metrics Format](https://prometheus.io/docs/instrumenting/exposition_formats/)

## License

This project is provided as-is for educational purposes.
