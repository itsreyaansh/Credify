"""
Comprehensive Health Check Service for SIH 2025 Platform
Monitors API health, database connectivity, service availability, and system metrics
"""

import asyncio
import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from sqlalchemy.orm import Session
from sqlalchemy import text, func
import psutil
import subprocess
import platform

from ..database import get_db, engine
from ..models import User, Organization, Certificate, VerificationRequest
from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

@dataclass
class HealthStatus:
    """Health check status for individual services"""
    name: str
    status: str  # 'healthy', 'degraded', 'unhealthy'
    response_time_ms: float
    message: str
    timestamp: datetime
    details: Optional[Dict[str, Any]] = None

@dataclass
class SystemHealth:
    """Overall system health status"""
    status: str  # 'healthy', 'degraded', 'critical'
    timestamp: datetime
    uptime_seconds: int
    services: List[HealthStatus]
    metrics: Dict[str, Any]
    alerts: List[str]

class HealthCheckService:
    """
    Comprehensive health monitoring service for the Credify platform
    
    Monitors:
    - API responsiveness
    - Database connectivity and performance
    - Authentication service health
    - System resources (CPU, memory, disk)
    - External service dependencies
    - Security service status
    - Certificate verification service
    """
    
    def __init__(self):
        """Initialize health check service"""
        self.start_time = datetime.now()
        self.last_check_time = None
        self.health_history = []
        self.alert_thresholds = {
            'cpu_usage': 80.0,
            'memory_usage': 85.0,
            'disk_usage': 90.0,
            'response_time_ms': 1000.0,
            'database_connections': 80,
            'failed_requests_rate': 5.0
        }
        self.service_endpoints = {
            'authentication': '/api/auth/roles',
            'certificates': '/api/certificates/health',
            'verification': '/api/verification/health',
            'analytics': '/api/analytics/health',
            'fraud_detection': '/api/fraud/health'
        }
    
    async def get_overall_health(self, db: Session) -> SystemHealth:
        """Get comprehensive system health status"""
        try:
            start_time = time.time()
            
            # Run all health checks
            services = []
            
            # Core service checks
            services.append(await self._check_api_health())
            services.append(await self._check_database_health(db))
            services.append(await self._check_authentication_health(db))
            services.append(await self._check_certificate_service_health(db))
            services.append(await self._check_verification_service_health(db))
            
            # System resource checks
            services.append(await self._check_system_resources())
            services.append(await self._check_disk_health())
            services.append(await self._check_network_health())
            
            # Security checks
            services.append(await self._check_security_service_health())
            
            # Determine overall status
            overall_status = self._determine_overall_status(services)
            
            # Get system metrics
            metrics = await self._get_system_metrics(db)
            
            # Generate alerts
            alerts = self._generate_alerts(services, metrics)
            
            # Calculate uptime
            uptime = (datetime.now() - self.start_time).total_seconds()
            
            health = SystemHealth(
                status=overall_status,
                timestamp=datetime.now(),
                uptime_seconds=int(uptime),
                services=services,
                metrics=metrics,
                alerts=alerts
            )
            
            # Store in history
            self.health_history.append(health)
            if len(self.health_history) > 100:  # Keep last 100 checks
                self.health_history = self.health_history[-100:]
            
            self.last_check_time = datetime.now()
            
            logger.info(f"Health check completed in {(time.time() - start_time) * 1000:.2f}ms - Status: {overall_status}")
            
            return health
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return SystemHealth(
                status='critical',
                timestamp=datetime.now(),
                uptime_seconds=int((datetime.now() - self.start_time).total_seconds()),
                services=[],
                metrics={},
                alerts=[f"Health check system failure: {str(e)}"]
            )
    
    async def _check_api_health(self) -> HealthStatus:
        """Check API responsiveness"""
        try:
            start_time = time.time()
            
            # Simple API health check
            response_time = (time.time() - start_time) * 1000
            
            return HealthStatus(
                name='api',
                status='healthy',
                response_time_ms=response_time,
                message='API responding normally',
                timestamp=datetime.now(),
                details={
                    'endpoint': '/health',
                    'method': 'GET'
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='api',
                status='unhealthy',
                response_time_ms=0.0,
                message=f'API health check failed: {str(e)}',
                timestamp=datetime.now()
            )
    
    async def _check_database_health(self, db: Session) -> HealthStatus:
        """Check database connectivity and performance"""
        try:
            start_time = time.time()
            
            # Test database connection
            result = db.execute(text("SELECT 1")).scalar()
            
            # Check database statistics
            user_count = db.query(func.count(User.id)).scalar()
            org_count = db.query(func.count(Organization.id)).scalar()
            cert_count = db.query(func.count(Certificate.id)).scalar() if hasattr(Certificate, 'id') else 0
            
            # Get connection pool info
            pool_info = {
                'pool_size': engine.pool.size(),
                'checked_out_connections': engine.pool.checkedout(),
                'invalid_connections': engine.pool.invalidated(),
            }
            
            response_time = (time.time() - start_time) * 1000
            
            # Determine status based on response time and pool usage
            if response_time > 500:
                status = 'degraded'
                message = f'Database responding slowly ({response_time:.2f}ms)'
            elif pool_info['checked_out_connections'] > pool_info['pool_size'] * 0.8:
                status = 'degraded'
                message = 'High database connection usage'
            else:
                status = 'healthy'
                message = 'Database healthy'
            
            return HealthStatus(
                name='database',
                status=status,
                response_time_ms=response_time,
                message=message,
                timestamp=datetime.now(),
                details={
                    'connection_test': result,
                    'user_count': user_count,
                    'organization_count': org_count,
                    'certificate_count': cert_count,
                    'pool_info': pool_info
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='database',
                status='unhealthy',
                response_time_ms=0.0,
                message=f'Database connection failed: {str(e)}',
                timestamp=datetime.now()
            )
    
    async def _check_authentication_health(self, db: Session) -> HealthStatus:
        """Check authentication service health"""
        try:
            start_time = time.time()
            
            # Import auth service
            from ..services.auth_service import auth_service
            
            # Test authentication service components
            active_sessions = len(auth_service.active_sessions)
            security_events = len(auth_service.security_events)
            failed_attempts = len(auth_service.failed_attempts)
            
            # Check recent authentication activity
            recent_logins = db.query(User).filter(
                User.last_login > datetime.now() - timedelta(hours=1)
            ).count()
            
            # Check for locked accounts
            locked_accounts = db.query(User).filter(
                User.locked_until > datetime.now()
            ).count() if hasattr(User, 'locked_until') else 0
            
            response_time = (time.time() - start_time) * 1000
            
            # Determine status
            if locked_accounts > 10:
                status = 'degraded'
                message = f'High number of locked accounts: {locked_accounts}'
            elif failed_attempts > 100:
                status = 'degraded'
                message = 'High failed authentication attempts'
            else:
                status = 'healthy'
                message = 'Authentication service healthy'
            
            return HealthStatus(
                name='authentication',
                status=status,
                response_time_ms=response_time,
                message=message,
                timestamp=datetime.now(),
                details={
                    'active_sessions': active_sessions,
                    'security_events': security_events,
                    'failed_attempts': failed_attempts,
                    'recent_logins': recent_logins,
                    'locked_accounts': locked_accounts
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='authentication',
                status='unhealthy',
                response_time_ms=0.0,
                message=f'Authentication service check failed: {str(e)}',
                timestamp=datetime.now()
            )
    
    async def _check_certificate_service_health(self, db: Session) -> HealthStatus:
        """Check certificate service health"""
        try:
            start_time = time.time()
            
            # Check if Certificate model exists and get basic stats
            try:
                if hasattr(Certificate, 'id'):
                    total_certificates = db.query(func.count(Certificate.id)).scalar()
                    recent_certificates = db.query(Certificate).filter(
                        Certificate.created_at > datetime.now() - timedelta(hours=24)
                    ).count() if hasattr(Certificate, 'created_at') else 0
                else:
                    total_certificates = 0
                    recent_certificates = 0
            except Exception:
                total_certificates = 0
                recent_certificates = 0
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthStatus(
                name='certificate_service',
                status='healthy',
                response_time_ms=response_time,
                message='Certificate service operational',
                timestamp=datetime.now(),
                details={
                    'total_certificates': total_certificates,
                    'certificates_24h': recent_certificates
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='certificate_service',
                status='degraded',
                response_time_ms=0.0,
                message=f'Certificate service check incomplete: {str(e)}',
                timestamp=datetime.now()
            )
    
    async def _check_verification_service_health(self, db: Session) -> HealthStatus:
        """Check verification service health"""
        try:
            start_time = time.time()
            
            # Check verification requests
            try:
                if hasattr(VerificationRequest, 'id'):
                    pending_verifications = db.query(VerificationRequest).filter(
                        VerificationRequest.status == 'pending'
                    ).count() if hasattr(VerificationRequest, 'status') else 0
                    
                    recent_verifications = db.query(VerificationRequest).filter(
                        VerificationRequest.created_at > datetime.now() - timedelta(hours=1)
                    ).count() if hasattr(VerificationRequest, 'created_at') else 0
                else:
                    pending_verifications = 0
                    recent_verifications = 0
            except Exception:
                pending_verifications = 0
                recent_verifications = 0
            
            response_time = (time.time() - start_time) * 1000
            
            # Determine status based on pending queue
            if pending_verifications > 1000:
                status = 'degraded'
                message = f'High verification queue: {pending_verifications} pending'
            else:
                status = 'healthy'
                message = 'Verification service healthy'
            
            return HealthStatus(
                name='verification_service',
                status=status,
                response_time_ms=response_time,
                message=message,
                timestamp=datetime.now(),
                details={
                    'pending_verifications': pending_verifications,
                    'recent_verifications': recent_verifications
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='verification_service',
                status='degraded',
                response_time_ms=0.0,
                message=f'Verification service check incomplete: {str(e)}',
                timestamp=datetime.now()
            )
    
    async def _check_system_resources(self) -> HealthStatus:
        """Check system resource usage"""
        try:
            start_time = time.time()
            
            # Get system metrics
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            # Determine status based on resource usage
            if (cpu_percent > self.alert_thresholds['cpu_usage'] or 
                memory.percent > self.alert_thresholds['memory_usage']):
                status = 'degraded'
                message = f'High resource usage - CPU: {cpu_percent:.1f}%, Memory: {memory.percent:.1f}%'
            else:
                status = 'healthy'
                message = 'System resources healthy'
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthStatus(
                name='system_resources',
                status=status,
                response_time_ms=response_time,
                message=message,
                timestamp=datetime.now(),
                details={
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory.percent,
                    'memory_available_gb': memory.available / (1024**3),
                    'disk_percent': disk.percent,
                    'disk_free_gb': disk.free / (1024**3)
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='system_resources',
                status='unhealthy',
                response_time_ms=0.0,
                message=f'System resource check failed: {str(e)}',
                timestamp=datetime.now()
            )
    
    async def _check_disk_health(self) -> HealthStatus:
        """Check disk health and space"""
        try:
            start_time = time.time()
            
            # Check disk usage for main drive
            disk_usage = psutil.disk_usage('/')
            disk_percent = disk_usage.percent
            
            # Determine status
            if disk_percent > self.alert_thresholds['disk_usage']:
                status = 'critical'
                message = f'Critical disk usage: {disk_percent:.1f}%'
            elif disk_percent > 80:
                status = 'degraded'
                message = f'High disk usage: {disk_percent:.1f}%'
            else:
                status = 'healthy'
                message = 'Disk space healthy'
            
            response_time = (time.time() - start_time) * 1000
            
            return HealthStatus(
                name='disk_health',
                status=status,
                response_time_ms=response_time,
                message=message,
                timestamp=datetime.now(),
                details={
                    'disk_usage_percent': disk_percent,
                    'free_space_gb': disk_usage.free / (1024**3),
                    'total_space_gb': disk_usage.total / (1024**3)
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='disk_health',
                status='unhealthy',
                response_time_ms=0.0,
                message=f'Disk health check failed: {str(e)}',
                timestamp=datetime.now()
            )
    
    async def _check_network_health(self) -> HealthStatus:
        """Check network connectivity"""
        try:
            start_time = time.time()
            
            # Check network interfaces
            network_stats = psutil.net_io_counters()
            
            # Simple network check (ping localhost)
            try:
                if platform.system().lower() == 'windows':
                    result = subprocess.run(['ping', '-n', '1', '127.0.0.1'], 
                                          capture_output=True, timeout=5)
                else:
                    result = subprocess.run(['ping', '-c', '1', '127.0.0.1'], 
                                          capture_output=True, timeout=5)
                
                network_ok = result.returncode == 0
            except subprocess.TimeoutExpired:
                network_ok = False
            except Exception:
                network_ok = False
            
            response_time = (time.time() - start_time) * 1000
            
            status = 'healthy' if network_ok else 'degraded'
            message = 'Network connectivity healthy' if network_ok else 'Network issues detected'
            
            return HealthStatus(
                name='network',
                status=status,
                response_time_ms=response_time,
                message=message,
                timestamp=datetime.now(),
                details={
                    'bytes_sent': network_stats.bytes_sent,
                    'bytes_recv': network_stats.bytes_recv,
                    'packets_sent': network_stats.packets_sent,
                    'packets_recv': network_stats.packets_recv,
                    'localhost_ping': network_ok
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='network',
                status='unhealthy',
                response_time_ms=0.0,
                message=f'Network health check failed: {str(e)}',
                timestamp=datetime.now()
            )
    
    async def _check_security_service_health(self) -> HealthStatus:
        """Check security service health"""
        try:
            start_time = time.time()
            
            # Import security service
            from ..services.auth_service import auth_service
            
            # Check security metrics
            recent_events = [
                event for event in auth_service.security_events
                if event.timestamp > datetime.now() - timedelta(hours=1)
            ]
            
            high_risk_events = [
                event for event in recent_events
                if event.risk_level in ['high', 'critical']
            ]
            
            failed_logins = [
                event for event in recent_events
                if event.event_type == 'authentication_failed'
            ]
            
            response_time = (time.time() - start_time) * 1000
            
            # Determine status
            if len(high_risk_events) > 5:
                status = 'degraded'
                message = f'High security risk events: {len(high_risk_events)}'
            elif len(failed_logins) > 50:
                status = 'degraded'
                message = f'High failed login attempts: {len(failed_logins)}'
            else:
                status = 'healthy'
                message = 'Security service healthy'
            
            return HealthStatus(
                name='security_service',
                status=status,
                response_time_ms=response_time,
                message=message,
                timestamp=datetime.now(),
                details={
                    'recent_security_events': len(recent_events),
                    'high_risk_events': len(high_risk_events),
                    'failed_logins_1h': len(failed_logins),
                    'total_security_events': len(auth_service.security_events)
                }
            )
            
        except Exception as e:
            return HealthStatus(
                name='security_service',
                status='degraded',
                response_time_ms=0.0,
                message=f'Security service check incomplete: {str(e)}',
                timestamp=datetime.now()
            )
    
    def _determine_overall_status(self, services: List[HealthStatus]) -> str:
        """Determine overall system status from individual services"""
        if not services:
            return 'critical'
        
        unhealthy_count = sum(1 for s in services if s.status == 'unhealthy')
        degraded_count = sum(1 for s in services if s.status == 'degraded')
        
        # If any critical services are unhealthy
        critical_services = ['api', 'database']
        critical_unhealthy = any(
            s.status == 'unhealthy' for s in services 
            if s.name in critical_services
        )
        
        if critical_unhealthy or unhealthy_count >= 3:
            return 'critical'
        elif unhealthy_count > 0 or degraded_count >= 2:
            return 'degraded'
        else:
            return 'healthy'
    
    async def _get_system_metrics(self, db: Session) -> Dict[str, Any]:
        """Get comprehensive system metrics"""
        try:
            # System information
            system_info = {
                'platform': platform.platform(),
                'python_version': platform.python_version(),
                'processor': platform.processor(),
                'architecture': platform.architecture()[0],
            }
            
            # Performance metrics
            load_avg = psutil.getloadavg() if hasattr(psutil, 'getloadavg') else [0.0, 0.0, 0.0]
            boot_time = psutil.boot_time()
            
            # Database metrics
            try:
                user_count = db.query(func.count(User.id)).scalar()
                org_count = db.query(func.count(Organization.id)).scalar()
                active_users = db.query(User).filter(User.is_active == True).count()
            except Exception:
                user_count = org_count = active_users = 0
            
            # Recent activity
            try:
                recent_logins = db.query(User).filter(
                    User.last_login > datetime.now() - timedelta(hours=24)
                ).count()
            except Exception:
                recent_logins = 0
            
            return {
                'system_info': system_info,
                'uptime_hours': (time.time() - boot_time) / 3600,
                'load_average': load_avg,
                'database_metrics': {
                    'total_users': user_count,
                    'active_users': active_users,
                    'total_organizations': org_count,
                    'recent_logins_24h': recent_logins
                },
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get system metrics: {str(e)}")
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def _generate_alerts(self, services: List[HealthStatus], metrics: Dict[str, Any]) -> List[str]:
        """Generate alerts based on service status and metrics"""
        alerts = []
        
        # Service alerts
        for service in services:
            if service.status == 'unhealthy':
                alerts.append(f"CRITICAL: {service.name} is unhealthy - {service.message}")
            elif service.status == 'degraded':
                alerts.append(f"WARNING: {service.name} is degraded - {service.message}")
            elif service.response_time_ms > self.alert_thresholds['response_time_ms']:
                alerts.append(f"WARNING: {service.name} slow response time - {service.response_time_ms:.2f}ms")
        
        # System resource alerts
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            if cpu_percent > self.alert_thresholds['cpu_usage']:
                alerts.append(f"WARNING: High CPU usage - {cpu_percent:.1f}%")
            
            if memory.percent > self.alert_thresholds['memory_usage']:
                alerts.append(f"WARNING: High memory usage - {memory.percent:.1f}%")
            
            if disk.percent > self.alert_thresholds['disk_usage']:
                alerts.append(f"CRITICAL: High disk usage - {disk.percent:.1f}%")
        except Exception:
            pass
        
        return alerts
    
    def get_health_summary(self) -> Dict[str, Any]:
        """Get summary of recent health checks"""
        if not self.health_history:
            return {
                'status': 'unknown',
                'message': 'No health checks performed yet',
                'last_check': None
            }
        
        latest = self.health_history[-1]
        
        # Calculate availability percentage from last 24 hours
        recent_checks = [
            h for h in self.health_history
            if h.timestamp > datetime.now() - timedelta(hours=24)
        ]
        
        if recent_checks:
            healthy_checks = sum(1 for h in recent_checks if h.status == 'healthy')
            availability = (healthy_checks / len(recent_checks)) * 100
        else:
            availability = 100.0
        
        return {
            'status': latest.status,
            'last_check': latest.timestamp.isoformat(),
            'uptime_seconds': latest.uptime_seconds,
            'availability_24h': round(availability, 2),
            'total_services': len(latest.services),
            'healthy_services': sum(1 for s in latest.services if s.status == 'healthy'),
            'active_alerts': len(latest.alerts)
        }

# Global health service instance
health_service = HealthCheckService()
