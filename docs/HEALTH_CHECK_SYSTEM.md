# API Health Check System Documentation

## Overview

The Credify Certificate Verification Platform includes a comprehensive health monitoring system designed to ensure system reliability, monitor performance, and provide detailed insights into all system components. This system is essential for production deployments and SIH 2025 demonstrations.

## Health Check Architecture

### Core Components

1. **HealthCheckService** - Central service for monitoring system health
2. **Health API Routes** - RESTful endpoints for accessing health information  
3. **System Integration** - Integrated with main FastAPI application
4. **Real-time Monitoring** - Continuous monitoring with historical data

### Monitoring Coverage

- **API Responsiveness** - API endpoint health and response times
- **Database Connectivity** - Connection status and performance metrics
- **Authentication Service** - Security service health and metrics
- **System Resources** - CPU, memory, disk, and network usage
- **Security Monitoring** - Failed attempts, locked accounts, security events
- **Certificate Services** - Certificate and verification service health
- **Network Health** - Connectivity and throughput monitoring

## API Endpoints

### Public Health Endpoints

#### Basic Health Check
```http
GET /api/health/
```
**Purpose**: Quick health check for load balancers and monitoring systems
**Authentication**: None required
**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2025-01-12T10:30:00.000Z",
  "message": "Credify Certificate Verification Platform is operational",
  "uptime_seconds": 86400,
  "version": "1.0.0"
}
```

#### Ping Endpoint
```http
GET /api/health/ping
```
**Purpose**: Simple connectivity test
**Response**:
```json
{
  "ping": "pong",
  "timestamp": "2025-01-12T10:30:00.000Z"
}
```

#### Status Endpoint
```http
GET /api/health/status
```
**Purpose**: Basic system information
**Response**:
```json
{
  "status": "operational",
  "service": "Credify Certificate Verification Platform",
  "version": "1.0.0",
  "environment": "production",
  "uptime_seconds": 86400,
  "timestamp": "2025-01-12T10:30:00.000Z"
}
```

### Container Health Endpoints

#### Readiness Probe
```http
GET /api/health/readiness
```
**Purpose**: Kubernetes readiness probe - checks if app is ready to serve traffic
**Response**:
```json
{
  "ready": true,
  "timestamp": "2025-01-12T10:30:00.000Z",
  "checks": {
    "database": true,
    "authentication": true
  },
  "message": "Ready to serve traffic"
}
```

#### Liveness Probe
```http
GET /api/health/liveness
```
**Purpose**: Kubernetes liveness probe - checks if app process is alive
**Response**:
```json
{
  "alive": true,
  "timestamp": "2025-01-12T10:30:00.000Z",
  "uptime_seconds": 86400,
  "message": "Application process is alive and responding"
}
```

### Authenticated Health Endpoints

#### Comprehensive Health Check
```http
GET /api/health/comprehensive
```
**Authentication**: Required - `system.health_check` or `analytics.view_all` permission
**Purpose**: Detailed system health with all component statuses

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2025-01-12T10:30:00.000Z",
  "uptime_seconds": 86400,
  "services": [
    {
      "name": "api",
      "status": "healthy",
      "response_time_ms": 15.2,
      "message": "API responding normally",
      "timestamp": "2025-01-12T10:30:00.000Z",
      "details": {
        "endpoint": "/health",
        "method": "GET"
      }
    },
    {
      "name": "database",
      "status": "healthy", 
      "response_time_ms": 25.8,
      "message": "Database healthy",
      "timestamp": "2025-01-12T10:30:00.000Z",
      "details": {
        "connection_test": 1,
        "user_count": 1250,
        "organization_count": 150,
        "certificate_count": 25000,
        "pool_info": {
          "pool_size": 20,
          "checked_out_connections": 3,
          "invalid_connections": 0
        }
      }
    }
  ],
  "metrics": {
    "system_info": {
      "platform": "Windows-10-10.0.22621-SP0",
      "python_version": "3.11.5",
      "processor": "Intel64 Family 6 Model 142 Stepping 10, GenuineIntel",
      "architecture": "64bit"
    },
    "uptime_hours": 24.0,
    "database_metrics": {
      "total_users": 1250,
      "active_users": 980,
      "total_organizations": 150,
      "recent_logins_24h": 85
    }
  },
  "alerts": [],
  "summary": {
    "status": "healthy",
    "last_check": "2025-01-12T10:30:00.000Z",
    "availability_24h": 99.9,
    "total_services": 9,
    "healthy_services": 9,
    "active_alerts": 0
  }
}
```

#### Health Summary
```http
GET /api/health/summary
```
**Authentication**: Required - `system.health_check` or `analytics.view_all` permission
**Purpose**: Quick overview of system health without running full checks

### Service-Specific Health Endpoints

#### Database Health
```http
GET /api/health/services/database
```
**Authentication**: Required - `system.health_check` permission

#### Authentication Service Health
```http
GET /api/health/services/authentication
```
**Authentication**: Required - `system.health_check` permission

#### Security Service Health
```http
GET /api/health/services/security
```
**Authentication**: Required - `security.audit` permission

### Monitoring and Metrics

#### System Metrics
```http
GET /api/health/metrics
```
**Authentication**: Required - `system.health_check` or `analytics.view_all` permission
**Purpose**: Detailed system metrics for monitoring dashboards

**Response**:
```json
{
  "system_metrics": {
    "system_info": {
      "platform": "Windows-10-10.0.22621-SP0",
      "python_version": "3.11.5",
      "processor": "Intel64 Family 6 Model 142 Stepping 10, GenuineIntel",
      "architecture": "64bit"
    },
    "uptime_hours": 24.0,
    "load_average": [0.5, 0.3, 0.2],
    "database_metrics": {
      "total_users": 1250,
      "active_users": 980,
      "total_organizations": 150,
      "recent_logins_24h": 85
    }
  },
  "runtime_metrics": {
    "cpu_usage": 25.4,
    "memory_usage": 68.2,
    "disk_usage": 45.8,
    "network_io": {
      "bytes_sent": 1048576000,
      "bytes_recv": 2097152000
    }
  },
  "health_service_metrics": {
    "total_checks_performed": 144,
    "last_check_time": "2025-01-12T10:29:30.000Z",
    "service_start_time": "2025-01-12T09:30:00.000Z"
  }
}
```

#### Active Alerts
```http
GET /api/health/alerts
```
**Authentication**: Required - `system.health_check` or `security.audit` permission

#### Health History
```http
GET /api/health/history?limit=20
```
**Authentication**: Required - `system.health_check` permission

### Admin Configuration Endpoints

#### Get Health Configuration
```http
GET /api/health/config
```
**Authentication**: Required - `central_admin` role

#### Update Alert Thresholds
```http
POST /api/health/config/thresholds
```
**Authentication**: Required - `central_admin` role
**Body**:
```json
{
  "cpu_usage": 85.0,
  "memory_usage": 90.0,
  "disk_usage": 95.0,
  "response_time_ms": 2000.0
}
```

### Testing and Development

#### Manual Health Check Trigger
```http
POST /api/health/trigger-check
```
**Authentication**: Required - `system.health_check` permission

#### Version Information
```http
GET /api/health/version
```
**Authentication**: None required

## Health Status Levels

### Status Classifications

1. **healthy** - All systems operational
2. **degraded** - Some non-critical issues detected
3. **critical** - Critical services affected or major issues

### Service Status Criteria

| Service | Healthy | Degraded | Unhealthy |
|---------|---------|----------|-----------|
| API | Response time < 100ms | Response time < 1000ms | Response time > 1000ms or errors |
| Database | Connection OK, < 500ms | Connection OK, > 500ms | Connection failed |
| Resources | CPU < 80%, Memory < 85% | CPU < 95%, Memory < 95% | Above thresholds |
| Authentication | Normal operation | High failed attempts | Service unavailable |
| Security | Normal events | High risk events | Critical security issues |

## Alert Thresholds

### Default Thresholds

```json
{
  "cpu_usage": 80.0,
  "memory_usage": 85.0,
  "disk_usage": 90.0,
  "response_time_ms": 1000.0,
  "database_connections": 80,
  "failed_requests_rate": 5.0
}
```

### Alert Levels

1. **INFO** - General information messages
2. **WARNING** - Issues that may need attention
3. **CRITICAL** - Immediate attention required

## Integration with Monitoring Systems

### Kubernetes Integration

The health check endpoints are designed to work seamlessly with Kubernetes:

```yaml
# Deployment configuration
spec:
  containers:
  - name: credify-api
    image: credify:latest
    ports:
    - containerPort: 8000
    livenessProbe:
      httpGet:
        path: /api/health/liveness
        port: 8000
      initialDelaySeconds: 30
      periodSeconds: 10
    readinessProbe:
      httpGet:
        path: /api/health/readiness
        port: 8000
      initialDelaySeconds: 5
      periodSeconds: 5
```

### Load Balancer Integration

Use the basic health endpoint for load balancer health checks:
- **URL**: `/api/health/`
- **Expected Status**: 200 OK
- **Expected Response**: `{"status": "healthy"}`

### Monitoring Dashboard Integration

#### Prometheus Metrics Format

The system can be extended to provide Prometheus-compatible metrics:

```
# CPU Usage
credify_cpu_usage_percent 25.4

# Memory Usage  
credify_memory_usage_percent 68.2

# Active Users
credify_active_users_total 980

# Response Time
credify_api_response_time_milliseconds 15.2
```

#### Grafana Dashboard

Key metrics to monitor:
- System uptime and availability
- Response times by endpoint
- Database connection pool usage
- Active user sessions
- Security events and alerts
- Resource utilization trends

## Troubleshooting Guide

### Common Issues and Solutions

#### Database Connection Issues
**Symptoms**: 
- `/api/health/readiness` returns 503
- Database service shows "unhealthy"

**Solutions**:
1. Check database server status
2. Verify connection string configuration
3. Check network connectivity
4. Review database logs

#### High Resource Usage Alerts
**Symptoms**:
- CPU/Memory alerts in `/api/health/alerts`
- System performance degradation

**Solutions**:
1. Check running processes
2. Review application logs for errors
3. Scale horizontally if needed
4. Optimize database queries

#### Authentication Service Issues
**Symptoms**:
- High failed login attempts
- Security service shows "degraded"

**Solutions**:
1. Review security event logs
2. Check for brute force attacks
3. Verify rate limiting configuration
4. Update security policies if needed

### Emergency Response

#### Critical System Failure
1. Check `/api/health/liveness` - if failing, restart application
2. Check `/api/health/readiness` - if failing, investigate dependencies
3. Review `/api/health/alerts` for specific issues
4. Check system resource usage via `/api/health/metrics`

#### Performance Degradation
1. Monitor response times in comprehensive health check
2. Check database performance metrics
3. Review system resource usage
4. Analyze recent security events

## Best Practices

### For System Administrators

1. **Regular Monitoring**: Set up automated monitoring of key health endpoints
2. **Alert Configuration**: Configure appropriate alert thresholds for your environment
3. **Log Analysis**: Regularly review health check logs and trends
4. **Capacity Planning**: Use metrics for capacity planning and scaling decisions

### For Developers

1. **Health-First Development**: Consider health checks when adding new services
2. **Graceful Degradation**: Design services to degrade gracefully under load
3. **Monitoring Integration**: Integrate custom metrics into the health system
4. **Testing**: Include health check endpoints in integration tests

### For DevOps Teams

1. **Container Orchestration**: Properly configure Kubernetes probes
2. **Load Balancing**: Use appropriate health check endpoints for load balancers
3. **Monitoring Stack**: Integrate with monitoring tools like Prometheus/Grafana
4. **Incident Response**: Include health check data in incident response procedures

## Security Considerations

### Access Control

- **Public Endpoints**: Basic health, ping, status, version - no authentication required
- **Monitoring Endpoints**: Require appropriate permissions for detailed information
- **Admin Endpoints**: Restricted to central administrators only

### Information Disclosure

- Public endpoints provide minimal information to prevent information leakage
- Detailed system information only available to authenticated users
- Sensitive configuration details protected by role-based access

### Rate Limiting

Health check endpoints respect the same rate limiting as other API endpoints to prevent abuse.

This comprehensive health check system ensures reliable monitoring and maintenance of the Credify Certificate Verification Platform, supporting both development and production environments for the SIH 2025 demonstration.
