#!/usr/bin/env python3
"""
Comprehensive test script for the Sidecar Pattern Application
Tests all requirements and validates the system functionality
"""

import subprocess
import requests
import json
import time
import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Color codes for output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

class TestResult:
    def __init__(self):
        self.tests = []
        self.passed = 0
        self.failed = 0
    
    def add_pass(self, test_name: str, details: str = ""):
        self.tests.append((True, test_name, details))
        self.passed += 1
        print(f"{Colors.GREEN}✓{Colors.END} {test_name}")
        if details:
            print(f"  {details}")
    
    def add_fail(self, test_name: str, error: str = ""):
        self.tests.append((False, test_name, error))
        self.failed += 1
        print(f"{Colors.RED}✗{Colors.END} {test_name}")
        if error:
            print(f"  Error: {error}")
    
    def summary(self):
        total = self.passed + self.failed
        print(f"\n{Colors.BLUE}Test Summary:{Colors.END}")
        print(f"  Total:  {total}")
        print(f"  {Colors.GREEN}Passed: {self.passed}{Colors.END}")
        print(f"  {Colors.RED}Failed: {self.failed}{Colors.END}")
        
        if self.failed == 0:
            print(f"\n{Colors.GREEN}All tests passed!{Colors.END}")
            return True
        else:
            print(f"\n{Colors.RED}{self.failed} tests failed{Colors.END}")
            return False

def run_docker_compose_check() -> bool:
    """Check if docker-compose is accessible and services are running"""
    try:
        result = subprocess.run(
            ["docker-compose", "ps"],
            cwd=".",
            capture_output=True,
            timeout=10
        )
        return result.returncode == 0
    except Exception as e:
        return False

def test_docker_environment(results: TestResult):
    """Test 1: Docker and Docker Compose Environment"""
    print(f"\n{Colors.BLUE}Testing Docker Environment...{Colors.END}")
    
    try:
        result = subprocess.run(
            ["docker", "--version"],
            capture_output=True,
            timeout=5
        )
        if result.returncode == 0:
            results.add_pass("Docker is installed", result.stdout.decode().strip())
        else:
            results.add_fail("Docker is installed", "Docker not available")
            return False
    except Exception as e:
        results.add_fail("Docker is installed", str(e))
        return False
    
    try:
        result = subprocess.run(
            ["docker-compose", "--version"],
            capture_output=True,
            timeout=5
        )
        if result.returncode == 0:
            results.add_pass("Docker Compose is installed", result.stdout.decode().strip())
        else:
            results.add_fail("Docker Compose is installed", "Docker Compose not found")
            return False
    except Exception as e:
        results.add_fail("Docker Compose is installed", str(e))
        return False
    
    return True

def test_file_structure(results: TestResult):
    """Test 2: Project File Structure"""
    print(f"\n{Colors.BLUE}Testing Project Structure...{Colors.END}")
    
    required_files = [
        "docker-compose.yml",
        ".env.example",
        "README.md",
        "user-service/Dockerfile",
        "user-service/server.py",
        "product-service/Dockerfile",
        "product-service/server.py",
        "order-service/Dockerfile",
        "order-service/server.py",
        "logging-sidecar/Dockerfile",
        "logging-sidecar/sidecar.py",
        "metrics-sidecar/Dockerfile",
        "metrics-sidecar/sidecar.py",
        "log-aggregator/Dockerfile",
        "log-aggregator/server.py"
    ]
    
    for file_path in required_files:
        if Path(file_path).exists():
            results.add_pass(f"File exists: {file_path}")
        else:
            results.add_fail(f"File exists: {file_path}", "File not found")

def validate_docker_compose_yaml(results: TestResult):
    """Test 3: Docker Compose YAML Structure"""
    print(f"\n{Colors.BLUE}Testing Docker Compose Configuration...{Colors.END}")
    
    try:
        with open("docker-compose.yml", "r") as f:
            import yaml
            config = yaml.safe_load(f)
        
        results.add_pass("YAML is valid", "docker-compose.yml parsed successfully")
        
        # Check for required services
        required_services = [
            "user-service", "user-logging-sidecar", "user-metrics-sidecar",
            "product-service", "product-logging-sidecar", "product-metrics-sidecar",
            "order-service", "order-logging-sidecar", "order-metrics-sidecar",
            "log-aggregator"
        ]
        
        services = config.get("services", {})
        
        for service in required_services:
            if service in services:
                results.add_pass(f"Service defined: {service}")
            else:
                results.add_fail(f"Service defined: {service}", "Service not found in compose file")
        
        # Check health checks
        app_services = ["user-service", "product-service", "order-service", "log-aggregator"]
        for service_name in app_services:
            if service_name in services:
                service_config = services[service_name]
                if "healthcheck" in service_config:
                    results.add_pass(f"Health check defined: {service_name}")
                else:
                    results.add_fail(f"Health check defined: {service_name}", "Healthcheck not found")
        
        # Check volumes
        if "volumes" in config:
            required_volumes = ["user_service_logs", "product_service_logs", "order_service_logs"]
            volumes = config["volumes"]
            for vol in required_volumes:
                if vol in volumes:
                    results.add_pass(f"Volume defined: {vol}")
                else:
                    results.add_fail(f"Volume defined: {vol}", "Volume not found")
        
        # Check depends_on
        for sidecar in ["user-logging-sidecar", "product-logging-sidecar", "order-logging-sidecar"]:
            if sidecar in services and "depends_on" in services[sidecar]:
                results.add_pass(f"Sidecar has dependencies: {sidecar}")
            else:
                results.add_fail(f"Sidecar has dependencies: {sidecar}", "depends_on not configured")
    
    except ImportError:
        results.add_fail("Validate YAML", "PyYAML not installed (optional test)")
    except Exception as e:
        results.add_fail("Validate YAML", str(e))

def validate_env_example(results: TestResult):
    """Test 4: Environment Variables Documentation"""
    print(f"\n{Colors.BLUE}Testing Environment Variables...{Colors.END}")
    
    try:
        with open(".env.example", "r") as f:
            content = f.read()
        
        required_vars = [
            "USER_SERVICE_PORT",
            "PRODUCT_SERVICE_PORT",
            "ORDER_SERVICE_PORT",
            "LOG_AGGREGATOR_PORT",
            "ENVIRONMENT"
        ]
        
        for var in required_vars:
            if var in content:
                results.add_pass(f"Variable documented: {var}")
            else:
                results.add_fail(f"Variable documented: {var}", "Not found in .env.example")
    
    except Exception as e:
        results.add_fail("Validate .env.example", str(e))

def test_services_health(results: TestResult, timeout: int = 180):
    """Test 5: Services Health Checks (requires Docker running)"""
    print(f"\n{Colors.BLUE}Testing Services Health (waiting up to {timeout}s)...{Colors.END}")
    
    if not run_docker_compose_check():
        results.add_fail("Services running", "Docker daemon not accessible or compose services not running")
        return
    
    services_to_check = [
        ("user-service", 3001),
        ("product-service", 3002),
        ("order-service", 3003),
        ("log-aggregator", 8080)
    ]
    
    start_time = time.time()
    healthy_services = set()
    
    while time.time() - start_time < timeout:
        for service_name, port in services_to_check:
            if service_name in healthy_services:
                continue
            
            try:
                response = requests.get(f"http://localhost:{port}/health", timeout=2)
                if response.status_code == 200:
                    healthy_services.add(service_name)
                    results.add_pass(f"Service healthy: {service_name}:{port}")
            except:
                pass
        
        if len(healthy_services) == len(services_to_check):
            break
        
        time.sleep(5)
    
    for service_name, port in services_to_check:
        if service_name not in healthy_services:
            results.add_fail(f"Service healthy: {service_name}:{port}", "Health check timeout or failed")

def test_application_endpoints(results: TestResult):
    """Test 6: Application Endpoints"""
    print(f"\n{Colors.BLUE}Testing Application Endpoints...{Colors.END}")
    
    endpoints = [
        ("user-service", 3001, "/users"),
        ("product-service", 3002, "/products"),
        ("order-service", 3003, "/orders")
    ]
    
    for service_name, port, endpoint in endpoints:
        try:
            response = requests.get(f"http://localhost:{port}{endpoint}", timeout=2)
            if response.status_code == 200:
                results.add_pass(f"Endpoint: {service_name}{endpoint}", f"Status: {response.status_code}")
            else:
                results.add_fail(f"Endpoint: {service_name}{endpoint}", f"Status: {response.status_code}")
        except Exception as e:
            results.add_fail(f"Endpoint: {service_name}{endpoint}", str(e))

def test_metrics_endpoints(results: TestResult):
    """Test 7: Metrics Endpoints"""
    print(f"\n{Colors.BLUE}Testing Metrics Endpoints...{Colors.END}")
    
    endpoints = [
        ("user-service raw", 3001, "/metrics"),
        ("product-service raw", 3002, "/metrics"),
        ("order-service raw", 3003, "/metrics"),
        ("user-metrics sidecar", 9101, "/metrics"),
        ("product-metrics sidecar", 9102, "/metrics"),
        ("order-metrics sidecar", 9103, "/metrics")
    ]
    
    for service_name, port, endpoint in endpoints:
        try:
            response = requests.get(f"http://localhost:{port}{endpoint}", timeout=2)
            if response.status_code == 200:
                content_type = response.headers.get("content-type", "")
                if "text/plain" in content_type:
                    # Validate Prometheus format
                    if "http_requests_total" in response.text or "active_connections" in response.text:
                        results.add_pass(f"Metrics endpoint: {service_name}:{port}{endpoint}")
                    else:
                        results.add_fail(f"Metrics endpoint: {service_name}:{port}{endpoint}", "Invalid metrics format")
                else:
                    results.add_fail(f"Metrics endpoint: {service_name}:{port}{endpoint}", f"Wrong content-type: {content_type}")
            else:
                results.add_fail(f"Metrics endpoint: {service_name}:{port}{endpoint}", f"Status: {response.status_code}")
        except Exception as e:
            results.add_fail(f"Metrics endpoint: {service_name}:{port}{endpoint}", str(e))

def test_log_aggregator(results: TestResult):
    """Test 8: Log Aggregator Endpoints"""
    print(f"\n{Colors.BLUE}Testing Log Aggregator...{Colors.END}")
    
    # Test GET /logs
    try:
        response = requests.get("http://localhost:8080/logs", timeout=2)
        if response.status_code == 200:
            logs = response.json()
            if isinstance(logs, list):
                results.add_pass("GET /logs endpoint", f"Returns {len(logs)} logs")
            else:
                results.add_fail("GET /logs endpoint", "Invalid response format")
        else:
            results.add_fail("GET /logs endpoint", f"Status: {response.status_code}")
    except Exception as e:
        results.add_fail("GET /logs endpoint", str(e))
    
    # Test POST /logs with sample log
    test_log = {
        "level": "info",
        "message": "Test log message",
        "timestamp": "2024-03-02T12:00:00Z",
        "service_name": "test-service",
        "environment": "development"
    }
    
    try:
        response = requests.post("http://localhost:8080/logs", json=test_log, timeout=2)
        if response.status_code == 202:
            results.add_pass("POST /logs endpoint", "Returns 202 Accepted")
        else:
            results.add_fail("POST /logs endpoint", f"Expected 202, got {response.status_code}")
    except Exception as e:
        results.add_fail("POST /logs endpoint", str(e))

def test_logging_pipeline(results: TestResult):
    """Test 9: Logging Pipeline"""
    print(f"\n{Colors.BLUE}Testing Logging Pipeline...{Colors.END}")
    
    try:
        # Make a request to trigger logs
        response = requests.get("http://localhost:3001/users", timeout=2)
        
        # Wait a moment for logs to be processed
        time.sleep(2)
        
        # Check if logs were aggregated
        response = requests.get("http://localhost:8080/logs", timeout=2)
        if response.status_code == 200:
            logs = response.json()
            
            # Check if logs have enriched fields
            has_enriched_logs = False
            for log in logs:
                if "service_name" in log and "environment" in log:
                    has_enriched_logs = True
                    break
            
            if has_enriched_logs:
                results.add_pass("Logging pipeline enriches logs", "Found enriched logs")
            else:
                results.add_fail("Logging pipeline enriches logs", "No enriched logs found yet (may need more time)")
    except Exception as e:
        results.add_fail("Logging pipeline", str(e))

def test_metrics_enrichment(results: TestResult):
    """Test 10: Metrics Enrichment"""
    print(f"\n{Colors.BLUE}Testing Metrics Enrichment...{Colors.END}")
    
    try:
        # Get metrics from sidecar
        response = requests.get("http://localhost:9101/metrics", timeout=2)
        if response.status_code == 200:
            metrics = response.text
            
            # Check for enriched labels
            if 'service_name="user-service"' in metrics:
                results.add_pass("Metrics enriched with service_name")
            else:
                results.add_fail("Metrics enriched with service_name", "Label not found")
            
            if 'environment="development"' in metrics:
                results.add_pass("Metrics enriched with environment")
            else:
                results.add_fail("Metrics enriched with environment", "Label not found")
    except Exception as e:
        results.add_fail("Metrics enrichment", str(e))

def main():
    """Run all tests"""
    print(f"{Colors.BLUE}{'='*60}")
    print("Sidecar Pattern Application - Comprehensive Test Suite")
    print(f"{'='*60}{Colors.END}\n")
    
    results = TestResult()
    
    # Run tests in order
    test_docker_environment(results)
    test_file_structure(results)
    validate_docker_compose_yaml(results)
    validate_env_example(results)
    
    # Check if Docker is running before continuing
    if run_docker_compose_check():
        test_services_health(results)
        test_application_endpoints(results)
        test_metrics_endpoints(results)
        test_log_aggregator(results)
        test_logging_pipeline(results)
        test_metrics_enrichment(results)
    else:
        print(f"\n{Colors.YELLOW}Note: Docker daemon is not running.{Colors.END}")
        print("Skipping runtime tests. Start Docker and run this script again to test:")
        print("  - Service health checks")
        print("  - API endpoints")
        print("  - Metrics collection")
        print("  - Logging pipeline")
    
    # Print summary
    success = results.summary()
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
