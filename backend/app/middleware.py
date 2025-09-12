"""
Comprehensive middleware for Credify application
Includes security, logging, monitoring, rate limiting, and request processing middleware
"""

import time
import uuid
import json
from datetime import datetime
from typing import Callable, Dict, Any, Optional
from fastapi import FastAPI, Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.gzip import GZipMiddleware
import logging
import asyncio

from app.config import get_settings
from app.logging_config import log_request, log_security_event, get_logger

settings = get_settings()
logger = get_logger("middleware")

# Rate limiting storage (in production, use Redis)
rate_limit_storage: Dict[str, Dict[str, Any]] = {}

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for comprehensive request logging"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate unique request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        request.state.request_start_time = time.time()
        
        # Extract client information
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "unknown")
        
        # Log incoming request
        logger.info(
            "Incoming request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "client_ip": client_ip,
                "user_agent": user_agent,
                "headers": dict(request.headers)
            }
        )
        
        # Process request
        try:
            response = await call_next(request)
            
            # Calculate response time
            response_time = time.time() - request.state.request_start_time
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{response_time:.3f}"
            
            # Log request completion
            log_request(
                method=request.method,
                url=request.url,
                status_code=response.status_code,
                response_time=response_time,
                ip_address=client_ip,
                user_agent=user_agent,
                request_id=request_id
            )
            
            return response
            
        except Exception as e:
            response_time = time.time() - request.state.request_start_time
            
            logger.error(
                "Request processing failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "url": str(request.url),
                    "error": str(e),
                    "response_time": response_time
                },
                exc_info=True
            )
            
            # Return error response
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "Internal server error",
                    "request_id": request_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )

class SecurityMiddleware(BaseHTTPMiddleware):
    """Security-focused middleware for threat detection and protection"""
    
    SUSPICIOUS_PATTERNS = [
        "union select", "drop table", "insert into", "delete from",
        "<script", "javascript:", "vbscript:", "onload=", "onerror=",
        "../", "../../", "passwd", "/etc/", "cmd.exe", "powershell"
    ]
    
    BLOCKED_AGENTS = [
        "sqlmap", "nikto", "nmap", "masscan", "dirbuster",
        "gobuster", "wpscan", "burpsuite"
    ]
    
    def __init__(self, app: FastAPI):
        super().__init__(app)
        self.failed_attempts = {}  # IP -> count and timestamp
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "").lower()
        
        # Check for blocked user agents
        for blocked_agent in self.BLOCKED_AGENTS:
            if blocked_agent in user_agent:
                log_security_event(
                    event_type="blocked_user_agent",
                    severity="high",
                    message=f"Blocked suspicious user agent: {user_agent}",
                    ip_address=client_ip
                )
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"error": "Access denied"}
                )
        
        # Check request content for suspicious patterns
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                # Read body for inspection (be careful with large files)
                body = await request.body()
                if body and len(body) < 1024 * 1024:  # Only check bodies < 1MB
                    body_str = body.decode('utf-8', errors='ignore').lower()
                    
                    for pattern in self.SUSPICIOUS_PATTERNS:
                        if pattern in body_str:
                            log_security_event(
                                event_type="suspicious_payload",
                                severity="high",
                                message=f"Suspicious pattern detected: {pattern}",
                                ip_address=client_ip,
                                pattern=pattern
                            )
                            return JSONResponse(
                                status_code=status.HTTP_400_BAD_REQUEST,
                                content={"error": "Invalid request"}
                            )
                
                # Rebuild request with body
                request._body = body
                
            except Exception as e:
                logger.warning(f"Could not inspect request body: {e}")
        
        # Check query parameters for suspicious patterns
        query_string = str(request.url.query).lower()
        for pattern in self.SUSPICIOUS_PATTERNS:
            if pattern in query_string:
                log_security_event(
                    event_type="suspicious_query",
                    severity="medium",
                    message=f"Suspicious query pattern: {pattern}",
                    ip_address=client_ip,
                    pattern=pattern
                )
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"error": "Invalid query parameters"}
                )
        
        # Process request normally
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        if not settings.DEBUG:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response

class RateLimitingMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware with IP-based and user-based limits"""
    
    def __init__(self, app: FastAPI, requests_per_minute: int = 60):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.cleanup_interval = 300  # Clean old entries every 5 minutes
        self.last_cleanup = time.time()
    
    def _cleanup_old_entries(self):
        """Remove old rate limit entries"""
        current_time = time.time()
        if current_time - self.last_cleanup > self.cleanup_interval:
            cutoff_time = current_time - 60  # Remove entries older than 1 minute
            
            for key in list(rate_limit_storage.keys()):
                entry = rate_limit_storage[key]
                entry["requests"] = [
                    req_time for req_time in entry["requests"] 
                    if req_time > cutoff_time
                ]
                if not entry["requests"]:
                    del rate_limit_storage[key]
            
            self.last_cleanup = current_time
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/", "/api/health"]:
            return await call_next(request)
        
        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()
        
        # Clean up old entries periodically
        self._cleanup_old_entries()
        
        # Initialize or get rate limit entry
        if client_ip not in rate_limit_storage:
            rate_limit_storage[client_ip] = {"requests": [], "blocked_until": None}
        
        entry = rate_limit_storage[client_ip]
        
        # Check if IP is currently blocked
        if entry.get("blocked_until") and current_time < entry["blocked_until"]:
            remaining_time = int(entry["blocked_until"] - current_time)
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "retry_after": remaining_time,
                    "message": f"Too many requests. Try again in {remaining_time} seconds."
                },
                headers={"Retry-After": str(remaining_time)}
            )
        
        # Remove requests older than 1 minute
        entry["requests"] = [
            req_time for req_time in entry["requests"] 
            if current_time - req_time < 60
        ]
        
        # Check rate limit
        if len(entry["requests"]) >= self.requests_per_minute:
            # Block IP for 5 minutes
            entry["blocked_until"] = current_time + 300
            
            log_security_event(
                event_type="rate_limit_exceeded",
                severity="medium",
                message=f"Rate limit exceeded for IP: {client_ip}",
                ip_address=client_ip,
                request_count=len(entry["requests"])
            )
            
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "Rate limit exceeded",
                    "retry_after": 300,
                    "message": "Too many requests. IP temporarily blocked."
                },
                headers={"Retry-After": "300"}
            )
        
        # Record this request
        entry["requests"].append(current_time)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = self.requests_per_minute - len(entry["requests"])
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))
        response.headers["X-RateLimit-Reset"] = str(int(current_time + 60))
        
        return response

class PerformanceMonitoringMiddleware(BaseHTTPMiddleware):
    """Monitor API performance and detect slow endpoints"""
    
    def __init__(self, app: FastAPI, slow_request_threshold: float = 5.0):
        super().__init__(app)
        self.slow_request_threshold = slow_request_threshold
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        # Process request
        response = await call_next(request)
        
        # Calculate response time
        response_time = time.time() - start_time
        
        # Log slow requests
        if response_time > self.slow_request_threshold:
            logger.warning(
                "Slow request detected",
                extra={
                    "method": request.method,
                    "url": str(request.url),
                    "response_time": response_time,
                    "status_code": response.status_code,
                    "threshold": self.slow_request_threshold
                }
            )
        
        # Add performance headers
        response.headers["X-Response-Time"] = f"{response_time:.3f}"
        response.headers["X-Performance-Status"] = "slow" if response_time > self.slow_request_threshold else "normal"
        
        return response

class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Limit request size to prevent abuse"""
    
    def __init__(self, app: FastAPI, max_size: int = 10 * 1024 * 1024):  # 10MB default
        super().__init__(app)
        self.max_size = max_size
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Check Content-Length header
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > self.max_size:
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={
                    "error": "Request too large",
                    "max_size": self.max_size,
                    "received_size": int(content_length)
                }
            )
        
        return await call_next(request)

class MaintenanceModeMiddleware(BaseHTTPMiddleware):
    """Maintenance mode middleware"""
    
    def __init__(self, app: FastAPI):
        super().__init__(app)
        self._maintenance_mode = False
        self._maintenance_message = "System under maintenance"
        self._allowed_paths = ["/health", "/api/health", "/admin"]
    
    def enable_maintenance(self, message: str = "System under maintenance"):
        """Enable maintenance mode"""
        self._maintenance_mode = True
        self._maintenance_message = message
    
    def disable_maintenance(self):
        """Disable maintenance mode"""
        self._maintenance_mode = False
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if (self._maintenance_mode and 
            request.url.path not in self._allowed_paths and
            not any(request.url.path.startswith(path) for path in self._allowed_paths)):
            
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "error": "Service unavailable",
                    "message": self._maintenance_message,
                    "maintenance_mode": True
                },
                headers={"Retry-After": "3600"}  # 1 hour
            )
        
        return await call_next(request)

# Global middleware instance
maintenance_middleware = None

def add_middleware(app: FastAPI):
    """Add all middleware to the FastAPI application"""
    global maintenance_middleware
    
    # Maintenance mode middleware (highest priority)
    maintenance_middleware = MaintenanceModeMiddleware(app)
    app.add_middleware(MaintenanceModeMiddleware)
    
    # Request size limiting
    app.add_middleware(RequestSizeLimitMiddleware, max_size=settings.MAX_FILE_SIZE)
    
    # Rate limiting (should be early)
    app.add_middleware(RateLimitingMiddleware, requests_per_minute=settings.RATE_LIMIT_PER_MINUTE)
    
    # Security middleware
    app.add_middleware(SecurityMiddleware)
    
    # Performance monitoring
    app.add_middleware(PerformanceMonitoringMiddleware, slow_request_threshold=5.0)
    
    # Request logging (should be early to catch all requests)
    app.add_middleware(RequestLoggingMiddleware)
    
    # Gzip compression
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # CORS (should be added last for preflight handling)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Response-Time", "X-RateLimit-Remaining"]
    )
    
    # Trusted host middleware (outermost)
    if not settings.DEBUG:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=[settings.DOMAIN, settings.API_DOMAIN, "localhost", "127.0.0.1"]
        )
    
    logger.info("All middleware configured successfully")

def enable_maintenance_mode(message: str = "System under maintenance"):
    """Enable maintenance mode globally"""
    global maintenance_middleware
    if maintenance_middleware:
        maintenance_middleware.enable_maintenance(message)

def disable_maintenance_mode():
    """Disable maintenance mode globally"""
    global maintenance_middleware
    if maintenance_middleware:
        maintenance_middleware.disable_maintenance()

# Exception handlers
async def validation_exception_handler(request: Request, exc):
    """Handle validation exceptions"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "Validation failed",
            "details": exc.errors() if hasattr(exc, 'errors') else str(exc),
            "request_id": getattr(request.state, 'request_id', 'unknown')
        }
    )

async def http_exception_handler(request: Request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "request_id": getattr(request.state, 'request_id', 'unknown')
        }
    )

async def general_exception_handler(request: Request, exc):
    """Handle general exceptions"""
    logger.error(
        "Unhandled exception",
        extra={
            "url": str(request.url),
            "method": request.method,
            "error": str(exc),
            "request_id": getattr(request.state, 'request_id', 'unknown')
        },
        exc_info=True
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred",
            "request_id": getattr(request.state, 'request_id', 'unknown')
        }
    )

# Export main functions
__all__ = [
    "add_middleware",
    "enable_maintenance_mode",
    "disable_maintenance_mode",
    "validation_exception_handler",
    "http_exception_handler", 
    "general_exception_handler"
]
