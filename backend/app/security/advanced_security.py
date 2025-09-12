"""
Advanced Security Features for Credify Platform
Smart India Hackathon 2025 - Team GenuineGurus

Implements rate limiting, security headers, and advanced protection measures
"""

import time
import hashlib
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta, timezone
from collections import defaultdict, deque
from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import redis
import json

logger = logging.getLogger(__name__)

class RateLimiter:
    """
    Advanced rate limiting with multiple strategies
    """
    
    def __init__(self, redis_client=None, fallback_to_memory=True):
        self.redis_client = redis_client
        self.fallback_to_memory = fallback_to_memory
        
        # Memory-based fallback
        self.memory_storage = defaultdict(lambda: {
            'requests': deque(),
            'blocked_until': None
        })
        
        # Rate limiting rules
        self.rules = {
            # Public endpoints
            'public': {
                'requests_per_minute': 60,
                'requests_per_hour': 1000,
                'burst_limit': 10,
                'block_duration_minutes': 15
            },
            # Authenticated users
            'authenticated': {
                'requests_per_minute': 120,
                'requests_per_hour': 5000,
                'burst_limit': 20,
                'block_duration_minutes': 5
            },
            # Admin users
            'admin': {
                'requests_per_minute': 300,
                'requests_per_hour': 10000,
                'burst_limit': 50,
                'block_duration_minutes': 2
            },
            # SIH Demo endpoints (more permissive for presentation)
            'demo': {
                'requests_per_minute': 200,
                'requests_per_hour': 2000,
                'burst_limit': 30,
                'block_duration_minutes': 5
            }
        }
    
    def _get_user_category(self, request: Request) -> str:
        """Determine user category for rate limiting"""
        path = request.url.path
        
        # Demo endpoints get special treatment
        if '/api/sih-demo' in path:
            return 'demo'
        
        # Check if user is authenticated
        auth_header = request.headers.get('authorization')
        if auth_header:
            # Could extract user role from JWT token here
            # For now, assume authenticated users are regular users
            return 'authenticated'
        
        return 'public'
    
    def _get_client_id(self, request: Request) -> str:
        """Generate unique client identifier"""
        # Try to get real IP from various headers
        ip = (
            request.headers.get('x-forwarded-for', '').split(',')[0].strip() or
            request.headers.get('x-real-ip') or
            request.client.host if request.client else 'unknown'
        )
        
        # Include user agent for more specific identification
        user_agent = request.headers.get('user-agent', '')
        user_agent_hash = hashlib.md5(user_agent.encode()).hexdigest()[:8]
        
        return f"{ip}:{user_agent_hash}"
    
    async def check_rate_limit(self, request: Request) -> Tuple[bool, Dict]:
        """
        Check if request should be rate limited
        Returns (is_allowed, info_dict)
        """
        client_id = self._get_client_id(request)
        category = self._get_user_category(request)
        rules = self.rules[category]
        
        now = datetime.now(timezone.utc)
        minute_ago = now - timedelta(minutes=1)
        hour_ago = now - timedelta(hours=1)
        
        try:
            if self.redis_client:
                return await self._check_redis_rate_limit(client_id, category, rules, now)
            else:
                return self._check_memory_rate_limit(client_id, category, rules, now, minute_ago, hour_ago)
        except Exception as e:
            logger.warning(f"Rate limiting error: {e}")
            # Fail open - allow request if rate limiting fails
            return True, {'error': str(e)}
    
    def _check_memory_rate_limit(self, client_id: str, category: str, rules: Dict, 
                                now: datetime, minute_ago: datetime, hour_ago: datetime) -> Tuple[bool, Dict]:
        """Memory-based rate limiting"""
        client_data = self.memory_storage[client_id]
        
        # Check if client is currently blocked
        if client_data['blocked_until'] and now < client_data['blocked_until']:
            return False, {
                'blocked_until': client_data['blocked_until'].isoformat(),
                'reason': 'rate_limited'
            }
        
        # Clean old requests
        requests = client_data['requests']
        while requests and requests[0] < minute_ago:
            requests.popleft()
        
        # Count requests in last minute and hour
        minute_requests = len([r for r in requests if r >= minute_ago])
        hour_requests = len([r for r in requests if r >= hour_ago])
        
        # Check rate limits
        info = {
            'category': category,
            'minute_requests': minute_requests,
            'hour_requests': hour_requests,
            'limits': rules
        }
        
        # Check burst limit (requests in last 10 seconds)
        burst_cutoff = now - timedelta(seconds=10)
        burst_requests = len([r for r in requests if r >= burst_cutoff])
        
        if burst_requests >= rules['burst_limit']:
            # Block for burst duration
            client_data['blocked_until'] = now + timedelta(minutes=rules['block_duration_minutes'])
            info['blocked_reason'] = 'burst_limit_exceeded'
            return False, info
        
        # Check per-minute limit
        if minute_requests >= rules['requests_per_minute']:
            client_data['blocked_until'] = now + timedelta(minutes=rules['block_duration_minutes'])
            info['blocked_reason'] = 'minute_limit_exceeded'
            return False, info
        
        # Check per-hour limit
        if hour_requests >= rules['requests_per_hour']:
            client_data['blocked_until'] = now + timedelta(minutes=rules['block_duration_minutes'] * 2)
            info['blocked_reason'] = 'hour_limit_exceeded'
            return False, info
        
        # Request is allowed, record it
        requests.append(now)
        
        return True, info
    
    async def _check_redis_rate_limit(self, client_id: str, category: str, rules: Dict, now: datetime) -> Tuple[bool, Dict]:
        """Redis-based rate limiting (for production)"""
        # Implementation for Redis-based rate limiting
        # This would be used in production for distributed rate limiting
        pipe = self.redis_client.pipeline()
        
        minute_key = f"rate_limit:{client_id}:minute:{now.strftime('%Y%m%d%H%M')}"
        hour_key = f"rate_limit:{client_id}:hour:{now.strftime('%Y%m%d%H')}"
        
        pipe.incr(minute_key)
        pipe.expire(minute_key, 60)
        pipe.incr(hour_key)
        pipe.expire(hour_key, 3600)
        
        results = await pipe.execute()
        minute_count = results[0]
        hour_count = results[2]
        
        info = {
            'category': category,
            'minute_requests': minute_count,
            'hour_requests': hour_count,
            'limits': rules
        }
        
        if minute_count > rules['requests_per_minute']:
            return False, {**info, 'blocked_reason': 'minute_limit_exceeded'}
        
        if hour_count > rules['requests_per_hour']:
            return False, {**info, 'blocked_reason': 'hour_limit_exceeded'}
        
        return True, info


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Add comprehensive security headers to all responses
    """
    
    def __init__(self, app, config: Dict = None):
        super().__init__(app)
        self.config = config or {}
        
        # Default security headers
        self.default_headers = {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' data:; "
                "connect-src 'self' https:; "
                "frame-ancestors 'none'"
            ),
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Permissions-Policy': (
                "camera=(), microphone=(), geolocation=(), "
                "payment=(), usb=(), magnetometer=(), gyroscope=()"
            ),
            'X-Permitted-Cross-Domain-Policies': 'none',
            'Cross-Origin-Embedder-Policy': 'require-corp',
            'Cross-Origin-Opener-Policy': 'same-origin',
            'Cross-Origin-Resource-Policy': 'same-origin'
        }
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Add security headers
        for header, value in self.default_headers.items():
            # Allow override from config
            header_value = self.config.get(header, value)
            if header_value:
                response.headers[header] = header_value
        
        # Add custom headers for Credify
        response.headers['X-Powered-By'] = 'Credify-API-v1.0'
        response.headers['X-SIH-Team'] = 'GenuineGurus'
        response.headers['X-API-Version'] = '1.0.0'
        
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware
    """
    
    def __init__(self, app, rate_limiter: RateLimiter):
        super().__init__(app)
        self.rate_limiter = rate_limiter
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path in ['/health', '/']:
            return await call_next(request)
        
        # Check rate limit
        is_allowed, info = await self.rate_limiter.check_rate_limit(request)
        
        if not is_allowed:
            logger.warning(f"Rate limit exceeded for {request.client.host}: {info}")
            
            # Return rate limit error
            return Response(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content=json.dumps({
                    'error': 'Rate limit exceeded',
                    'message': 'Too many requests. Please try again later.',
                    'details': {
                        'blocked_reason': info.get('blocked_reason'),
                        'category': info.get('category'),
                        'retry_after': '60 seconds'
                    }
                }),
                headers={
                    'Content-Type': 'application/json',
                    'Retry-After': '60',
                    'X-RateLimit-Limit': str(info.get('limits', {}).get('requests_per_minute', 0)),
                    'X-RateLimit-Remaining': '0',
                    'X-RateLimit-Reset': str(int(time.time()) + 60)
                }
            )
        
        # Add rate limit info headers to successful responses
        response = await call_next(request)
        
        if info:
            limits = info.get('limits', {})
            response.headers['X-RateLimit-Limit'] = str(limits.get('requests_per_minute', 0))
            response.headers['X-RateLimit-Remaining'] = str(max(0, 
                limits.get('requests_per_minute', 0) - info.get('minute_requests', 0)))
            response.headers['X-RateLimit-Reset'] = str(int(time.time()) + 60)
        
        return response


class IPWhitelistMiddleware(BaseHTTPMiddleware):
    """
    IP whitelisting for admin endpoints
    """
    
    def __init__(self, app, whitelist: List[str] = None, admin_paths: List[str] = None):
        super().__init__(app)
        self.whitelist = set(whitelist or ['127.0.0.1', 'localhost'])
        self.admin_paths = admin_paths or ['/api/admin', '/api/super-admin']
    
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        
        # Check if this is an admin path
        is_admin_path = any(path.startswith(admin_path) for admin_path in self.admin_paths)
        
        if is_admin_path:
            client_ip = (
                request.headers.get('x-forwarded-for', '').split(',')[0].strip() or
                request.headers.get('x-real-ip') or
                request.client.host if request.client else 'unknown'
            )
            
            if client_ip not in self.whitelist:
                logger.warning(f"Unauthorized admin access attempt from {client_ip}")
                return Response(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content=json.dumps({
                        'error': 'Access denied',
                        'message': 'Your IP address is not authorized to access admin endpoints'
                    }),
                    headers={'Content-Type': 'application/json'}
                )
        
        return await call_next(request)


class APIKeyValidator:
    """
    API Key validation for external integrations
    """
    
    def __init__(self, valid_keys: Dict[str, Dict] = None):
        self.valid_keys = valid_keys or {}
    
    def validate_api_key(self, api_key: str) -> Optional[Dict]:
        """Validate API key and return key info"""
        if not api_key:
            return None
        
        key_info = self.valid_keys.get(api_key)
        if not key_info:
            return None
        
        # Check if key is expired
        if key_info.get('expires_at'):
            expires_at = datetime.fromisoformat(key_info['expires_at'])
            if datetime.now(timezone.utc) > expires_at:
                return None
        
        # Check if key is active
        if not key_info.get('active', True):
            return None
        
        return key_info
    
    async def __call__(self, request: Request) -> Optional[Dict]:
        """FastAPI dependency for API key validation"""
        api_key = request.headers.get('X-API-Key')
        
        if not api_key:
            return None
        
        key_info = self.validate_api_key(api_key)
        if not key_info:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired API key"
            )
        
        return key_info


class SecurityConfig:
    """
    Centralized security configuration
    """
    
    @staticmethod
    def get_cors_config():
        """Get CORS configuration"""
        return {
            "allow_origins": [
                "http://localhost:3000",  # React dev server
                "http://localhost:8080",  # Vue dev server
                "http://127.0.0.1:3000",
                "http://127.0.0.1:8080",
                # Add production domains here
            ],
            "allow_credentials": True,
            "allow_methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
            "allow_headers": [
                "Accept",
                "Accept-Language",
                "Content-Type",
                "Content-Language",
                "Authorization",
                "X-API-Key",
                "X-Requested-With",
                "X-CSRF-Token",
                "Cache-Control"
            ],
            "expose_headers": [
                "X-RateLimit-Limit",
                "X-RateLimit-Remaining",
                "X-RateLimit-Reset",
                "X-Total-Count",
                "X-Page-Count"
            ]
        }
    
    @staticmethod
    def get_security_headers():
        """Get security headers configuration"""
        return {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'SAMEORIGIN',  # Allow for SIH demo iframe
            'X-XSS-Protection': '1; mode=block',
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Content-Security-Policy': (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net; "
                "img-src 'self' data: https: blob:; "
                "font-src 'self' https://fonts.gstatic.com data:; "
                "connect-src 'self' https: wss: ws:; "
                "frame-src 'self' https:; "
                "media-src 'self' data: blob:;"
            )
        }
    
    @staticmethod
    def get_trusted_ips():
        """Get trusted IP addresses for admin access"""
        return [
            '127.0.0.1',
            'localhost',
            '::1',
            # Add your trusted IPs for admin access
        ]


# Usage functions for easy integration
def setup_advanced_security(app, redis_client=None):
    """
    Set up all advanced security features on FastAPI app
    """
    
    # Initialize rate limiter
    rate_limiter = RateLimiter(redis_client=redis_client)
    
    # Add middlewares in correct order (last added = first executed)
    app.add_middleware(SecurityHeadersMiddleware, config=SecurityConfig.get_security_headers())
    app.add_middleware(RateLimitMiddleware, rate_limiter=rate_limiter)
    app.add_middleware(IPWhitelistMiddleware, 
                      whitelist=SecurityConfig.get_trusted_ips(),
                      admin_paths=['/api/admin', '/api/super-admin'])
    
    logger.info("✅ Advanced security features enabled")
    
    return {
        'rate_limiter': rate_limiter,
        'api_key_validator': APIKeyValidator(),
        'security_config': SecurityConfig
    }
