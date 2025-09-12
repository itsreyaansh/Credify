"""
API Health Check routes for comprehensive system monitoring
Provides health status, metrics, and monitoring endpoints for SIH 2025 platform
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
import logging
import time

from ..database import get_db
from ..services.health_service import health_service, HealthStatus, SystemHealth
from ..services.auth_service import auth_service
from ..api.auth import require_permissions, require_role, get_current_user_advanced

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/health", tags=["Health Check"])

# Pydantic models for health check responses

class HealthCheckResponse(BaseModel):
    """Basic health check response"""
    status: str
    timestamp: str
    message: str
    uptime_seconds: int
    version: str = "1.0.0"

class ServiceHealthResponse(BaseModel):
    """Individual service health response"""
    name: str
    status: str
    response_time_ms: float
    message: str
    timestamp: str
    details: Optional[Dict[str, Any]] = None

class SystemHealthResponse(BaseModel):
    """Comprehensive system health response"""
    status: str
    timestamp: str
    uptime_seconds: int
    services: List[ServiceHealthResponse]
    metrics: Dict[str, Any]
    alerts: List[str]
    summary: Dict[str, Any]

class HealthSummaryResponse(BaseModel):
    """Health summary response"""
    status: str
    last_check: Optional[str]
    uptime_seconds: int
    availability_24h: float
    total_services: int
    healthy_services: int
    active_alerts: int

class ReadinessResponse(BaseModel):
    """Readiness check response"""
    ready: bool
    timestamp: str
    checks: Dict[str, bool]
    message: str

class LivenessResponse(BaseModel):
    """Liveness check response"""
    alive: bool
    timestamp: str
    uptime_seconds: int
    message: str

# Basic Health Endpoints (Public)

@router.get("/", response_model=HealthCheckResponse)
async def basic_health_check():
    """
    Basic health check endpoint
    
    Returns simple health status without detailed metrics.
    Used by load balancers and monitoring systems for quick health checks.
    """
    try:
        uptime = int((datetime.now() - health_service.start_time).total_seconds())
        
        return HealthCheckResponse(
            status="healthy",
            timestamp=datetime.now().isoformat(),
            message="Credify Certificate Verification Platform is operational",
            uptime_seconds=uptime,
            version="1.0.0"
        )
        
    except Exception as e:
        logger.error(f"Basic health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Health check failed"
        )

@router.get("/ping")
async def ping():
    """
    Simple ping endpoint for basic connectivity testing
    """
    return {"ping": "pong", "timestamp": datetime.now().isoformat()}

@router.get("/status")
async def get_status():
    """
    Simple status endpoint with basic information
    """
    try:
        uptime = int((datetime.now() - health_service.start_time).total_seconds())
        
        return {
            "status": "operational",
            "service": "Credify Certificate Verification Platform",
            "version": "1.0.0",
            "environment": "production",  # This would come from config
            "uptime_seconds": uptime,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Status check failed: {str(e)}")
        return {
            "status": "error",
            "message": str(e),
            "timestamp": datetime.now().isoformat()
        }

# Kubernetes/Container Health Checks

@router.get("/readiness", response_model=ReadinessResponse)
async def readiness_check(db: Session = Depends(get_db)):
    """
    Kubernetes readiness probe
    
    Checks if the application is ready to serve traffic.
    This includes database connectivity and critical service availability.
    """
    try:
        start_time = time.time()
        checks = {}
        
        # Database connectivity check
        try:
            from sqlalchemy import text
            db.execute(text("SELECT 1")).scalar()
            checks["database"] = True
        except Exception as e:
            logger.error(f"Database readiness check failed: {str(e)}")
            checks["database"] = False
        
        # Authentication service check
        try:
            # Simple check to see if auth service is available
            auth_service.ROLE_HIERARCHY  # Access a basic property
            checks["authentication"] = True
        except Exception as e:
            logger.error(f"Auth service readiness check failed: {str(e)}")
            checks["authentication"] = False
        
        # Critical services check
        critical_ready = all(checks.values())
        
        response_time = (time.time() - start_time) * 1000
        
        response = ReadinessResponse(
            ready=critical_ready,
            timestamp=datetime.now().isoformat(),
            checks=checks,
            message="Ready to serve traffic" if critical_ready else "Not ready - critical services unavailable"
        )
        
        if not critical_ready:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=response.dict()
            )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Readiness check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Readiness check failed"
        )

@router.get("/liveness", response_model=LivenessResponse)
async def liveness_check():
    """
    Kubernetes liveness probe
    
    Checks if the application process is alive and functioning.
    Should be lightweight and not depend on external services.
    """
    try:
        uptime = int((datetime.now() - health_service.start_time).total_seconds())
        
        return LivenessResponse(
            alive=True,
            timestamp=datetime.now().isoformat(),
            uptime_seconds=uptime,
            message="Application process is alive and responding"
        )
        
    except Exception as e:
        logger.error(f"Liveness check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Liveness check failed"
        )

# Comprehensive Health Endpoints (Authenticated)

@router.get("/comprehensive", response_model=SystemHealthResponse)
async def comprehensive_health_check(
    current_user: Dict[str, Any] = Depends(require_permissions("system.health_check", "analytics.view_all")),
    db: Session = Depends(get_db)
):
    """
    Comprehensive system health check with detailed metrics
    
    Requires authentication and appropriate permissions.
    Provides detailed health information for all system components.
    """
    try:
        # Run comprehensive health check
        system_health = await health_service.get_overall_health(db)
        
        # Convert to response format
        service_responses = [
            ServiceHealthResponse(
                name=service.name,
                status=service.status,
                response_time_ms=service.response_time_ms,
                message=service.message,
                timestamp=service.timestamp.isoformat(),
                details=service.details
            )
            for service in system_health.services
        ]
        
        # Get health summary
        summary = health_service.get_health_summary()
        
        return SystemHealthResponse(
            status=system_health.status,
            timestamp=system_health.timestamp.isoformat(),
            uptime_seconds=system_health.uptime_seconds,
            services=service_responses,
            metrics=system_health.metrics,
            alerts=system_health.alerts,
            summary=summary
        )
        
    except Exception as e:
        logger.error(f"Comprehensive health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Comprehensive health check failed"
        )

@router.get("/summary", response_model=HealthSummaryResponse)
async def health_summary(
    current_user: Dict[str, Any] = Depends(require_permissions("system.health_check", "analytics.view_all"))
):
    """
    Get health summary with key metrics
    
    Provides a quick overview of system health without running full checks.
    """
    try:
        summary = health_service.get_health_summary()
        
        return HealthSummaryResponse(
            status=summary.get('status', 'unknown'),
            last_check=summary.get('last_check'),
            uptime_seconds=summary.get('uptime_seconds', 0),
            availability_24h=summary.get('availability_24h', 100.0),
            total_services=summary.get('total_services', 0),
            healthy_services=summary.get('healthy_services', 0),
            active_alerts=summary.get('active_alerts', 0)
        )
        
    except Exception as e:
        logger.error(f"Health summary failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Health summary failed"
        )

# Service-Specific Health Endpoints

@router.get("/services/database")
async def database_health(
    current_user: Dict[str, Any] = Depends(require_permissions("system.health_check")),
    db: Session = Depends(get_db)
):
    """
    Detailed database health check
    """
    try:
        service_health = await health_service._check_database_health(db)
        
        return ServiceHealthResponse(
            name=service_health.name,
            status=service_health.status,
            response_time_ms=service_health.response_time_ms,
            message=service_health.message,
            timestamp=service_health.timestamp.isoformat(),
            details=service_health.details
        )
        
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database health check failed"
        )

@router.get("/services/authentication")
async def authentication_health(
    current_user: Dict[str, Any] = Depends(require_permissions("system.health_check")),
    db: Session = Depends(get_db)
):
    """
    Detailed authentication service health check
    """
    try:
        service_health = await health_service._check_authentication_health(db)
        
        return ServiceHealthResponse(
            name=service_health.name,
            status=service_health.status,
            response_time_ms=service_health.response_time_ms,
            message=service_health.message,
            timestamp=service_health.timestamp.isoformat(),
            details=service_health.details
        )
        
    except Exception as e:
        logger.error(f"Authentication health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication health check failed"
        )

@router.get("/services/security")
async def security_health(
    current_user: Dict[str, Any] = Depends(require_permissions("security.audit")),
    db: Session = Depends(get_db)
):
    """
    Detailed security service health check
    """
    try:
        service_health = await health_service._check_security_service_health()
        
        return ServiceHealthResponse(
            name=service_health.name,
            status=service_health.status,
            response_time_ms=service_health.response_time_ms,
            message=service_health.message,
            timestamp=service_health.timestamp.isoformat(),
            details=service_health.details
        )
        
    except Exception as e:
        logger.error(f"Security health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Security health check failed"
        )

# Metrics and Monitoring

@router.get("/metrics")
async def get_system_metrics(
    current_user: Dict[str, Any] = Depends(require_permissions("system.health_check", "analytics.view_all")),
    db: Session = Depends(get_db)
):
    """
    Get detailed system metrics for monitoring
    """
    try:
        metrics = await health_service._get_system_metrics(db)
        
        # Add additional runtime metrics
        import psutil
        
        runtime_metrics = {
            'cpu_usage': psutil.cpu_percent(interval=0.1),
            'memory_usage': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'network_io': {
                'bytes_sent': psutil.net_io_counters().bytes_sent,
                'bytes_recv': psutil.net_io_counters().bytes_recv
            }
        }
        
        return {
            'system_metrics': metrics,
            'runtime_metrics': runtime_metrics,
            'health_service_metrics': {
                'total_checks_performed': len(health_service.health_history),
                'last_check_time': health_service.last_check_time.isoformat() if health_service.last_check_time else None,
                'service_start_time': health_service.start_time.isoformat()
            },
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"System metrics failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="System metrics failed"
        )

@router.get("/alerts")
async def get_active_alerts(
    current_user: Dict[str, Any] = Depends(require_permissions("system.health_check", "security.audit")),
    db: Session = Depends(get_db)
):
    """
    Get active system alerts and warnings
    """
    try:
        # Get latest health check to retrieve alerts
        if health_service.health_history:
            latest_health = health_service.health_history[-1]
            alerts = latest_health.alerts
        else:
            alerts = []
        
        # Categorize alerts by severity
        critical_alerts = [alert for alert in alerts if alert.startswith("CRITICAL:")]
        warning_alerts = [alert for alert in alerts if alert.startswith("WARNING:")]
        info_alerts = [alert for alert in alerts if not (alert.startswith("CRITICAL:") or alert.startswith("WARNING:"))]
        
        return {
            'total_alerts': len(alerts),
            'critical_count': len(critical_alerts),
            'warning_count': len(warning_alerts),
            'info_count': len(info_alerts),
            'alerts': {
                'critical': critical_alerts,
                'warning': warning_alerts,
                'info': info_alerts
            },
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Get alerts failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Get alerts failed"
        )

@router.get("/history")
async def get_health_history(
    current_user: Dict[str, Any] = Depends(require_permissions("system.health_check")),
    limit: int = 20
):
    """
    Get recent health check history
    """
    try:
        # Get recent health checks
        recent_history = health_service.health_history[-limit:] if health_service.health_history else []
        
        # Convert to response format
        history_data = []
        for health_check in recent_history:
            history_data.append({
                'timestamp': health_check.timestamp.isoformat(),
                'status': health_check.status,
                'uptime_seconds': health_check.uptime_seconds,
                'total_services': len(health_check.services),
                'healthy_services': sum(1 for s in health_check.services if s.status == 'healthy'),
                'degraded_services': sum(1 for s in health_check.services if s.status == 'degraded'),
                'unhealthy_services': sum(1 for s in health_check.services if s.status == 'unhealthy'),
                'alert_count': len(health_check.alerts)
            })
        
        return {
            'history': history_data,
            'total_records': len(history_data),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Get health history failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Get health history failed"
        )

# Admin-only Configuration Endpoints

@router.get("/config")
async def get_health_config(
    current_user: Dict[str, Any] = Depends(require_role("central_admin"))
):
    """
    Get health check configuration and thresholds
    """
    return {
        'alert_thresholds': health_service.alert_thresholds,
        'service_endpoints': health_service.service_endpoints,
        'check_interval_seconds': 60,  # This would come from config
        'retention_hours': 24,
        'max_history_records': 100,
        'timestamp': datetime.now().isoformat()
    }

@router.post("/config/thresholds")
async def update_alert_thresholds(
    thresholds: Dict[str, float],
    current_user: Dict[str, Any] = Depends(require_role("central_admin"))
):
    """
    Update alert thresholds (central admin only)
    """
    try:
        # Validate thresholds
        valid_keys = set(health_service.alert_thresholds.keys())
        provided_keys = set(thresholds.keys())
        
        if not provided_keys.issubset(valid_keys):
            invalid_keys = provided_keys - valid_keys
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid threshold keys: {list(invalid_keys)}"
            )
        
        # Update thresholds
        for key, value in thresholds.items():
            if isinstance(value, (int, float)) and value > 0:
                health_service.alert_thresholds[key] = float(value)
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid threshold value for {key}: {value}"
                )
        
        logger.info(f"Alert thresholds updated by {current_user['email']}: {thresholds}")
        
        return {
            'message': 'Alert thresholds updated successfully',
            'updated_thresholds': thresholds,
            'current_thresholds': health_service.alert_thresholds,
            'updated_by': current_user['email'],
            'timestamp': datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update thresholds failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Update thresholds failed"
        )

# Testing and Development Endpoints

@router.post("/trigger-check")
async def trigger_health_check(
    current_user: Dict[str, Any] = Depends(require_permissions("system.health_check")),
    db: Session = Depends(get_db)
):
    """
    Manually trigger a comprehensive health check
    """
    try:
        logger.info(f"Manual health check triggered by {current_user['email']}")
        
        # Run health check
        system_health = await health_service.get_overall_health(db)
        
        return {
            'message': 'Health check completed',
            'status': system_health.status,
            'timestamp': system_health.timestamp.isoformat(),
            'triggered_by': current_user['email'],
            'services_checked': len(system_health.services),
            'alerts_generated': len(system_health.alerts)
        }
        
    except Exception as e:
        logger.error(f"Trigger health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Trigger health check failed"
        )

@router.get("/version")
async def get_version_info():
    """
    Get application version and build information
    """
    try:
        import sys
        import platform
        
        return {
            'application': 'Credify Certificate Verification Platform',
            'version': '1.0.0',
            'build_date': '2025-01-12',  # This would come from build process
            'python_version': sys.version,
            'platform': platform.platform(),
            'environment': 'production',  # This would come from config
            'api_version': 'v1',
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Version info failed: {str(e)}")
        return {
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }
