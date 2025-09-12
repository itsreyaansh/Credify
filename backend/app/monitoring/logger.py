"""
Advanced Logging and Monitoring System for Credify Platform
Smart India Hackathon 2025 - Team GenuineGurus

Provides comprehensive logging, metrics collection, and monitoring capabilities
"""

import logging
import logging.handlers
import json
import time
import os
import sys
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
from functools import wraps
import psutil
import threading
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
import asyncio

# Import for performance monitoring
try:
    import prometheus_client
    from prometheus_client import Counter, Histogram, Gauge, Info
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False

@dataclass
class LogEntry:
    """Structured log entry for JSON logging"""
    timestamp: str
    level: str
    message: str
    logger_name: str
    module: str
    function: str
    line_number: int
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    trace_id: Optional[str] = None
    extra_data: Optional[Dict[str, Any]] = None

@dataclass
class PerformanceMetrics:
    """Performance metrics data structure"""
    cpu_percent: float
    memory_percent: float
    disk_usage: float
    network_io: Dict[str, int]
    active_connections: int
    response_times: List[float]
    request_count: int
    error_count: int
    timestamp: str

class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging"""
    
    def __init__(self, include_extra=True):
        super().__init__()
        self.include_extra = include_extra
    
    def format(self, record):
        # Create structured log entry
        log_entry = LogEntry(
            timestamp=datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            level=record.levelname,
            message=record.getMessage(),
            logger_name=record.name,
            module=record.module,
            function=record.funcName,
            line_number=record.lineno,
            request_id=getattr(record, 'request_id', None),
            user_id=getattr(record, 'user_id', None),
            session_id=getattr(record, 'session_id', None),
            trace_id=getattr(record, 'trace_id', None)
        )
        
        # Add extra data if available
        if self.include_extra and hasattr(record, 'extra_data'):
            log_entry.extra_data = record.extra_data
        
        # Add exception info if present
        log_dict = asdict(log_entry)
        if record.exc_info:
            log_dict['exception'] = self.formatException(record.exc_info)
        
        return json.dumps(log_dict, ensure_ascii=False)

class CredifyLogger:
    """
    Advanced logging system with structured logging, performance monitoring,
    and SIH demo features
    """
    
    def __init__(self, name: str = "credify", log_level: str = "INFO"):
        self.name = name
        self.log_level = getattr(logging, log_level.upper())
        self.loggers = {}
        self.metrics_enabled = True
        self.performance_monitor = None
        
        # Performance metrics storage
        self.metrics = defaultdict(list)
        self.request_times = deque(maxlen=1000)  # Store last 1000 request times
        self.error_counts = defaultdict(int)
        
        # Prometheus metrics (if available)
        if PROMETHEUS_AVAILABLE:
            self._setup_prometheus_metrics()
        
        # Initialize logging configuration
        self._setup_logging()
        
        # Start performance monitoring
        if self.metrics_enabled:
            self._start_performance_monitoring()
    
    def _setup_logging(self):
        """Set up logging configuration"""
        
        # Create logs directory
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # Main application logger
        main_logger = logging.getLogger(self.name)
        main_logger.setLevel(self.log_level)
        main_logger.handlers.clear()
        
        # Console handler with colored output
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        main_logger.addHandler(console_handler)
        
        # File handler with JSON formatting
        file_handler = logging.handlers.RotatingFileHandler(
            log_dir / "credify.log",
            maxBytes=50 * 1024 * 1024,  # 50MB
            backupCount=5
        )
        file_handler.setLevel(self.log_level)
        file_handler.setFormatter(JSONFormatter())
        main_logger.addHandler(file_handler)
        
        # Error file handler
        error_handler = logging.handlers.RotatingFileHandler(
            log_dir / "credify_errors.log",
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=3
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(JSONFormatter())
        main_logger.addHandler(error_handler)
        
        # SIH Demo specific handler
        demo_handler = logging.handlers.RotatingFileHandler(
            log_dir / "sih_demo.log",
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=2
        )
        demo_handler.setLevel(logging.INFO)
        demo_handler.setFormatter(JSONFormatter())
        
        # Create demo logger
        demo_logger = logging.getLogger(f"{self.name}.sih_demo")
        demo_logger.setLevel(logging.INFO)
        demo_logger.addHandler(demo_handler)
        
        # Performance logger
        perf_handler = logging.handlers.RotatingFileHandler(
            log_dir / "performance.log",
            maxBytes=20 * 1024 * 1024,  # 20MB
            backupCount=3
        )
        perf_handler.setLevel(logging.INFO)
        perf_handler.setFormatter(JSONFormatter())
        
        perf_logger = logging.getLogger(f"{self.name}.performance")
        perf_logger.setLevel(logging.INFO)
        perf_logger.addHandler(perf_handler)
        
        # Store loggers
        self.loggers = {
            'main': main_logger,
            'demo': demo_logger,
            'performance': perf_logger
        }
    
    def _setup_prometheus_metrics(self):
        """Set up Prometheus metrics"""
        self.request_counter = Counter(
            'credify_requests_total',
            'Total number of requests',
            ['method', 'endpoint', 'status']
        )
        
        self.request_duration = Histogram(
            'credify_request_duration_seconds',
            'Request duration in seconds',
            ['method', 'endpoint']
        )
        
        self.active_users = Gauge(
            'credify_active_users',
            'Number of active users'
        )
        
        self.fraud_detections = Counter(
            'credify_fraud_detections_total',
            'Total number of fraud detections',
            ['fraud_type', 'confidence_level']
        )
        
        self.verification_accuracy = Gauge(
            'credify_verification_accuracy',
            'Current verification accuracy percentage'
        )
        
        self.system_info = Info(
            'credify_system_info',
            'System information'
        )
        
        # Set system info
        self.system_info.info({
            'version': '1.0.0',
            'team': 'GenuineGurus',
            'hackathon': 'SIH2025',
            'python_version': sys.version
        })
    
    def _start_performance_monitoring(self):
        """Start background performance monitoring"""
        def monitor_performance():
            while True:
                try:
                    metrics = self._collect_system_metrics()
                    
                    # Log performance metrics
                    self.log_performance("system_metrics", extra_data=asdict(metrics))
                    
                    # Update Prometheus metrics
                    if PROMETHEUS_AVAILABLE:
                        self.active_users.set(metrics.active_connections)
                        if metrics.response_times:
                            avg_response_time = sum(metrics.response_times) / len(metrics.response_times)
                            # Update histogram with average (simplified)
                    
                    time.sleep(30)  # Collect metrics every 30 seconds
                    
                except Exception as e:
                    self.get_logger('main').error(f"Performance monitoring error: {e}")
                    time.sleep(60)  # Wait longer on error
        
        # Start monitoring thread
        monitor_thread = threading.Thread(target=monitor_performance, daemon=True)
        monitor_thread.start()
        self.performance_monitor = monitor_thread
    
    def _collect_system_metrics(self) -> PerformanceMetrics:
        """Collect system performance metrics"""
        # CPU and memory usage
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Network I/O
        net_io = psutil.net_io_counters()
        network_io = {
            'bytes_sent': net_io.bytes_sent,
            'bytes_recv': net_io.bytes_recv,
            'packets_sent': net_io.packets_sent,
            'packets_recv': net_io.packets_recv
        }
        
        # Connection count (simplified)
        try:
            connections = len(psutil.net_connections())
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            connections = 0
        
        # Recent response times and request metrics
        response_times = list(self.request_times)
        request_count = len(response_times)
        error_count = sum(self.error_counts.values())
        
        return PerformanceMetrics(
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            disk_usage=(disk.used / disk.total) * 100,
            network_io=network_io,
            active_connections=connections,
            response_times=response_times,
            request_count=request_count,
            error_count=error_count,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
    
    def get_logger(self, logger_type: str = 'main') -> logging.Logger:
        """Get logger instance"""
        return self.loggers.get(logger_type, self.loggers['main'])
    
    def log_request(self, method: str, endpoint: str, status_code: int, 
                   duration_ms: float, user_id: str = None, **kwargs):
        """Log API request with metrics"""
        logger = self.get_logger('main')
        
        # Record timing
        self.request_times.append(duration_ms / 1000)  # Convert to seconds
        
        # Count errors
        if status_code >= 400:
            self.error_counts[f"{status_code}"] += 1
        
        # Update Prometheus metrics
        if PROMETHEUS_AVAILABLE:
            self.request_counter.labels(
                method=method,
                endpoint=endpoint,
                status=str(status_code)
            ).inc()
            
            self.request_duration.labels(
                method=method,
                endpoint=endpoint
            ).observe(duration_ms / 1000)
        
        # Structured logging
        extra_data = {
            'request_method': method,
            'endpoint': endpoint,
            'status_code': status_code,
            'duration_ms': duration_ms,
            'user_id': user_id,
            **kwargs
        }
        
        level = logging.ERROR if status_code >= 500 else (
            logging.WARNING if status_code >= 400 else logging.INFO
        )
        
        logger.log(level, f"API Request: {method} {endpoint} - {status_code}",
                  extra={'extra_data': extra_data, 'user_id': user_id})
    
    def log_fraud_detection(self, certificate_id: str, fraud_type: str, 
                           confidence: float, detected: bool, **kwargs):
        """Log fraud detection event"""
        logger = self.get_logger('main')
        
        # Classify confidence level
        confidence_level = "high" if confidence > 0.8 else (
            "medium" if confidence > 0.6 else "low"
        )
        
        # Update Prometheus metrics
        if PROMETHEUS_AVAILABLE and detected:
            self.fraud_detections.labels(
                fraud_type=fraud_type,
                confidence_level=confidence_level
            ).inc()
        
        extra_data = {
            'certificate_id': certificate_id,
            'fraud_type': fraud_type,
            'confidence_score': confidence,
            'fraud_detected': detected,
            'confidence_level': confidence_level,
            **kwargs
        }
        
        level = logging.WARNING if detected else logging.INFO
        message = f"Fraud Detection: {fraud_type} - {'DETECTED' if detected else 'CLEAR'}"
        
        logger.log(level, message, extra={'extra_data': extra_data})
    
    def log_verification(self, certificate_number: str, institution: str,
                        is_authentic: bool, confidence: float, processing_time_ms: float,
                        **kwargs):
        """Log certificate verification event"""
        logger = self.get_logger('main')
        
        extra_data = {
            'certificate_number': certificate_number,
            'institution': institution,
            'is_authentic': is_authentic,
            'confidence_score': confidence,
            'processing_time_ms': processing_time_ms,
            **kwargs
        }
        
        message = f"Certificate Verification: {certificate_number} - {'AUTHENTIC' if is_authentic else 'SUSPICIOUS'}"
        
        logger.info(message, extra={'extra_data': extra_data})
    
    def log_sih_demo_event(self, event_type: str, judge_name: str = None,
                          scenario: str = None, **kwargs):
        """Log SIH demo specific events"""
        logger = self.get_logger('demo')
        
        extra_data = {
            'event_type': event_type,
            'judge_name': judge_name,
            'scenario': scenario,
            'hackathon': 'SIH2025',
            'team': 'GenuineGurus',
            **kwargs
        }
        
        message = f"SIH Demo Event: {event_type}"
        if judge_name:
            message += f" - Judge: {judge_name}"
        
        logger.info(message, extra={'extra_data': extra_data})
    
    def log_performance(self, metric_type: str, value: float = None, **kwargs):
        """Log performance metrics"""
        logger = self.get_logger('performance')
        
        extra_data = {
            'metric_type': metric_type,
            'value': value,
            **kwargs
        }
        
        logger.info(f"Performance Metric: {metric_type}", 
                   extra={'extra_data': extra_data})
    
    def log_security_event(self, event_type: str, severity: str, 
                          ip_address: str = None, user_id: str = None, **kwargs):
        """Log security-related events"""
        logger = self.get_logger('main')
        
        extra_data = {
            'security_event_type': event_type,
            'severity': severity,
            'ip_address': ip_address,
            'user_id': user_id,
            **kwargs
        }
        
        level = getattr(logging, severity.upper(), logging.INFO)
        message = f"Security Event: {event_type}"
        
        logger.log(level, message, extra={'extra_data': extra_data, 'user_id': user_id})
    
    @contextmanager
    def log_execution_time(self, operation: str, logger_type: str = 'main'):
        """Context manager to log execution time"""
        start_time = time.time()
        logger = self.get_logger(logger_type)
        
        try:
            yield
        finally:
            execution_time = (time.time() - start_time) * 1000  # Convert to ms
            
            extra_data = {
                'operation': operation,
                'execution_time_ms': execution_time
            }
            
            logger.info(f"Operation completed: {operation}",
                       extra={'extra_data': extra_data})
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get current metrics summary"""
        recent_times = list(self.request_times)
        
        return {
            'request_metrics': {
                'total_requests': len(recent_times),
                'avg_response_time_ms': sum(recent_times) * 1000 / len(recent_times) if recent_times else 0,
                'error_counts': dict(self.error_counts),
                'requests_per_minute': len([t for t in recent_times if time.time() - t < 60])
            },
            'system_metrics': asdict(self._collect_system_metrics()),
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
    
    def export_prometheus_metrics(self) -> str:
        """Export Prometheus metrics"""
        if not PROMETHEUS_AVAILABLE:
            return "# Prometheus client not available"
        
        return prometheus_client.generate_latest().decode('utf-8')

# Performance monitoring decorator
def monitor_performance(operation_name: str = None):
    """Decorator to monitor function performance"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            
            with credify_logger.log_execution_time(op_name):
                return func(*args, **kwargs)
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            
            with credify_logger.log_execution_time(op_name):
                return await func(*args, **kwargs)
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else wrapper
    return decorator

# Global logger instance
credify_logger = CredifyLogger()

# Convenience functions
def get_logger(logger_type: str = 'main') -> logging.Logger:
    """Get logger instance"""
    return credify_logger.get_logger(logger_type)

def log_api_request(method: str, endpoint: str, status_code: int, 
                   duration_ms: float, **kwargs):
    """Log API request"""
    return credify_logger.log_request(method, endpoint, status_code, duration_ms, **kwargs)

def log_fraud_detection(certificate_id: str, fraud_type: str, confidence: float, 
                       detected: bool, **kwargs):
    """Log fraud detection"""
    return credify_logger.log_fraud_detection(certificate_id, fraud_type, confidence, detected, **kwargs)

def log_sih_demo_event(event_type: str, **kwargs):
    """Log SIH demo event"""
    return credify_logger.log_sih_demo_event(event_type, **kwargs)

def get_metrics_summary() -> Dict[str, Any]:
    """Get current metrics summary"""
    return credify_logger.get_metrics_summary()

# Example usage
if __name__ == "__main__":
    # Test the logging system
    logger = get_logger()
    
    logger.info("Credify logging system initialized")
    
    # Test structured logging
    log_api_request("GET", "/api/certificates/verify", 200, 245.7, user_id="test_user")
    log_fraud_detection("CERT123", "tampering", 0.95, True, indicators=["font_inconsistency"])
    log_sih_demo_event("judge_challenge_start", judge_name="Dr. Test", scenario="fraud_detection")
    
    # Test performance monitoring
    @monitor_performance("test_operation")
    def test_function():
        time.sleep(0.1)
        return "completed"
    
    result = test_function()
    logger.info(f"Test function result: {result}")
    
    # Print metrics summary
    import pprint
    pprint.pprint(get_metrics_summary())
