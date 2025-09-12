"""
Advanced caching system for Credify application
Supports Redis backend, local memory cache, and hybrid caching strategies
"""

import json
import asyncio
import pickle
import hashlib
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, List, Union, Callable
from functools import wraps
import logging

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

from app.config import get_settings
from app.logging_config import get_logger

settings = get_settings()
logger = get_logger("cache")

class CacheManager:
    """Advanced cache manager with multiple backends"""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.local_cache: Dict[str, Dict[str, Any]] = {}
        self.cache_stats = {
            "hits": 0,
            "misses": 0,
            "redis_operations": 0,
            "local_operations": 0
        }
        
        # Initialize Redis connection if available
        if REDIS_AVAILABLE and settings.REDIS_URL:
            self._init_redis()
        
        logger.info(f"Cache manager initialized. Redis available: {self.redis_available}")
    
    def _init_redis(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=False,
                socket_connect_timeout=5,
                socket_keepalive=True,
                health_check_interval=30
            )
            logger.info("Redis cache backend initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Redis: {e}")
            self.redis_client = None
    
    @property
    def redis_available(self) -> bool:
        """Check if Redis is available"""
        return self.redis_client is not None
    
    def _generate_key(self, key: str, namespace: str = "credify") -> str:
        """Generate cache key with namespace"""
        return f"{namespace}:{key}"
    
    def _serialize_value(self, value: Any) -> bytes:
        """Serialize value for storage"""
        try:
            # Try JSON first for simple types
            json.dumps(value)
            return json.dumps({
                "type": "json",
                "data": value,
                "timestamp": datetime.utcnow().isoformat()
            }).encode('utf-8')
        except (TypeError, ValueError):
            # Fallback to pickle for complex objects
            return pickle.dumps({
                "type": "pickle",
                "data": value,
                "timestamp": datetime.utcnow().isoformat()
            })
    
    def _deserialize_value(self, data: bytes) -> Any:
        """Deserialize cached value"""
        try:
            # Try JSON first
            parsed = json.loads(data.decode('utf-8'))
            if parsed.get("type") == "json":
                return parsed["data"]
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass
        
        # Fallback to pickle
        try:
            parsed = pickle.loads(data)
            if isinstance(parsed, dict) and parsed.get("type") == "pickle":
                return parsed["data"]
            return parsed
        except Exception as e:
            logger.error(f"Failed to deserialize cached value: {e}")
            return None
    
    async def get(self, key: str, namespace: str = "credify") -> Optional[Any]:
        """Get value from cache"""
        cache_key = self._generate_key(key, namespace)
        
        # Try Redis first if available
        if self.redis_available:
            try:
                data = await self.redis_client.get(cache_key)
                if data:
                    self.cache_stats["hits"] += 1
                    self.cache_stats["redis_operations"] += 1
                    return self._deserialize_value(data)
            except Exception as e:
                logger.warning(f"Redis get failed for key {cache_key}: {e}")
        
        # Fallback to local cache
        if cache_key in self.local_cache:
            entry = self.local_cache[cache_key]
            
            # Check expiration
            if entry["expires_at"] and datetime.utcnow() > entry["expires_at"]:
                del self.local_cache[cache_key]
                self.cache_stats["misses"] += 1
                return None
            
            self.cache_stats["hits"] += 1
            self.cache_stats["local_operations"] += 1
            return entry["value"]
        
        self.cache_stats["misses"] += 1
        return None
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        namespace: str = "credify"
    ) -> bool:
        """Set value in cache"""
        cache_key = self._generate_key(key, namespace)
        serialized_value = self._serialize_value(value)
        
        success = False
        
        # Store in Redis if available
        if self.redis_available:
            try:
                if ttl:
                    await self.redis_client.setex(cache_key, ttl, serialized_value)
                else:
                    await self.redis_client.set(cache_key, serialized_value)
                self.cache_stats["redis_operations"] += 1
                success = True
            except Exception as e:
                logger.warning(f"Redis set failed for key {cache_key}: {e}")
        
        # Store in local cache as backup
        expires_at = datetime.utcnow() + timedelta(seconds=ttl) if ttl else None
        self.local_cache[cache_key] = {
            "value": value,
            "created_at": datetime.utcnow(),
            "expires_at": expires_at
        }
        self.cache_stats["local_operations"] += 1
        
        # Limit local cache size (LRU eviction)
        if len(self.local_cache) > 1000:
            oldest_key = min(
                self.local_cache.keys(),
                key=lambda k: self.local_cache[k]["created_at"]
            )
            del self.local_cache[oldest_key]
        
        return success or True  # Return True if at least local cache succeeded
    
    async def delete(self, key: str, namespace: str = "credify") -> bool:
        """Delete value from cache"""
        cache_key = self._generate_key(key, namespace)
        success = False
        
        # Delete from Redis
        if self.redis_available:
            try:
                deleted = await self.redis_client.delete(cache_key)
                self.cache_stats["redis_operations"] += 1
                success = deleted > 0
            except Exception as e:
                logger.warning(f"Redis delete failed for key {cache_key}: {e}")
        
        # Delete from local cache
        if cache_key in self.local_cache:
            del self.local_cache[cache_key]
            success = True
        
        return success
    
    async def exists(self, key: str, namespace: str = "credify") -> bool:
        """Check if key exists in cache"""
        value = await self.get(key, namespace)
        return value is not None
    
    async def clear_namespace(self, namespace: str = "credify") -> int:
        """Clear all keys in a namespace"""
        count = 0
        
        # Clear from Redis
        if self.redis_available:
            try:
                pattern = f"{namespace}:*"
                keys = await self.redis_client.keys(pattern)
                if keys:
                    count += await self.redis_client.delete(*keys)
                self.cache_stats["redis_operations"] += 1
            except Exception as e:
                logger.warning(f"Redis clear namespace failed: {e}")
        
        # Clear from local cache
        keys_to_delete = [
            key for key in self.local_cache.keys()
            if key.startswith(f"{namespace}:")
        ]
        for key in keys_to_delete:
            del self.local_cache[key]
            count += 1
        
        return count
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        stats = self.cache_stats.copy()
        stats.update({
            "redis_available": self.redis_available,
            "local_cache_size": len(self.local_cache),
            "hit_rate": (
                stats["hits"] / (stats["hits"] + stats["misses"])
                if (stats["hits"] + stats["misses"]) > 0 else 0
            )
        })
        
        # Add Redis info if available
        if self.redis_available:
            try:
                redis_info = await self.redis_client.info("memory")
                stats["redis_memory"] = {
                    "used_memory": redis_info.get("used_memory"),
                    "used_memory_human": redis_info.get("used_memory_human"),
                    "maxmemory": redis_info.get("maxmemory")
                }
            except Exception as e:
                logger.warning(f"Failed to get Redis stats: {e}")
        
        return stats
    
    async def cleanup_expired(self) -> int:
        """Cleanup expired entries from local cache"""
        current_time = datetime.utcnow()
        expired_keys = []
        
        for key, entry in self.local_cache.items():
            if entry["expires_at"] and current_time > entry["expires_at"]:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.local_cache[key]
        
        logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
        return len(expired_keys)

# Global cache instance
cache_manager = CacheManager()

# Decorator for caching function results
def cached(
    ttl: int = 300,
    key_func: Optional[Callable] = None,
    namespace: str = "credify",
    skip_cache: Optional[Callable] = None
):
    """
    Decorator to cache function results
    
    Args:
        ttl: Time to live in seconds
        key_func: Function to generate cache key from args
        namespace: Cache namespace
        skip_cache: Function to determine if caching should be skipped
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                # Default key generation
                key_parts = [func.__name__]
                key_parts.extend(str(arg) for arg in args)
                key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
                cache_key = hashlib.md5("|".join(key_parts).encode()).hexdigest()
            
            # Check if we should skip cache
            if skip_cache and skip_cache(*args, **kwargs):
                return await func(*args, **kwargs)
            
            # Try to get from cache
            cached_result = await cache_manager.get(cache_key, namespace)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await cache_manager.set(cache_key, result, ttl, namespace)
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            # For sync functions, create async wrapper
            async def async_func():
                return func(*args, **kwargs)
            
            return asyncio.run(async_wrapper(*args, **kwargs))
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator

# Specialized cache functions
async def cache_user_data(user_id: str, data: Dict[str, Any], ttl: int = 900) -> bool:
    """Cache user data with 15-minute default TTL"""
    return await cache_manager.set(f"user:{user_id}", data, ttl, "users")

async def get_cached_user_data(user_id: str) -> Optional[Dict[str, Any]]:
    """Get cached user data"""
    return await cache_manager.get(f"user:{user_id}", "users")

async def cache_certificate_data(cert_id: str, data: Dict[str, Any], ttl: int = 3600) -> bool:
    """Cache certificate data with 1-hour default TTL"""
    return await cache_manager.set(f"cert:{cert_id}", data, ttl, "certificates")

async def get_cached_certificate_data(cert_id: str) -> Optional[Dict[str, Any]]:
    """Get cached certificate data"""
    return await cache_manager.get(f"cert:{cert_id}", "certificates")

async def cache_verification_result(
    verification_id: str,
    result: Dict[str, Any],
    ttl: int = 1800
) -> bool:
    """Cache verification result with 30-minute default TTL"""
    return await cache_manager.set(f"verification:{verification_id}", result, ttl, "verifications")

async def get_cached_verification_result(verification_id: str) -> Optional[Dict[str, Any]]:
    """Get cached verification result"""
    return await cache_manager.get(f"verification:{verification_id}", "verifications")

async def cache_fraud_analysis(
    analysis_id: str,
    analysis: Dict[str, Any],
    ttl: int = 7200
) -> bool:
    """Cache fraud analysis with 2-hour default TTL"""
    return await cache_manager.set(f"fraud:{analysis_id}", analysis, ttl, "fraud")

async def get_cached_fraud_analysis(analysis_id: str) -> Optional[Dict[str, Any]]:
    """Get cached fraud analysis"""
    return await cache_manager.get(f"fraud:{analysis_id}", "fraud")

# Cache warming functions
async def warm_user_cache(user_ids: List[str]) -> int:
    """Pre-warm user cache with frequently accessed users"""
    from app.models import User
    from app.database import SessionLocal
    
    warmed = 0
    db = SessionLocal()
    
    try:
        for user_id in user_ids:
            user = db.query(User).filter(User.id == user_id).first()
            if user:
                user_data = {
                    "id": user.id,
                    "email": user.email,
                    "role": user.role,
                    "is_active": user.is_active,
                    "last_cached": datetime.utcnow().isoformat()
                }
                await cache_user_data(user_id, user_data)
                warmed += 1
    
    except Exception as e:
        logger.error(f"Failed to warm user cache: {e}")
    finally:
        db.close()
    
    return warmed

# Cache health check
async def check_cache_health() -> Dict[str, Any]:
    """Check cache system health"""
    health = {
        "status": "healthy",
        "backends": [],
        "stats": await cache_manager.get_stats()
    }
    
    # Check Redis health
    if cache_manager.redis_available:
        try:
            await cache_manager.redis_client.ping()
            health["backends"].append({"name": "redis", "status": "healthy"})
        except Exception as e:
            health["backends"].append({
                "name": "redis",
                "status": "unhealthy",
                "error": str(e)
            })
            health["status"] = "degraded"
    
    # Local cache is always available
    health["backends"].append({"name": "local", "status": "healthy"})
    
    return health

# Periodic cache maintenance
async def run_cache_maintenance():
    """Run periodic cache maintenance tasks"""
    logger.info("Starting cache maintenance")
    
    # Cleanup expired local entries
    expired_count = await cache_manager.cleanup_expired()
    
    # Log stats
    stats = await cache_manager.get_stats()
    logger.info(
        "Cache maintenance completed",
        extra={
            "expired_cleaned": expired_count,
            "hit_rate": stats["hit_rate"],
            "local_cache_size": stats["local_cache_size"]
        }
    )

# Export main components
__all__ = [
    "cache_manager",
    "cached",
    "cache_user_data",
    "get_cached_user_data", 
    "cache_certificate_data",
    "get_cached_certificate_data",
    "cache_verification_result",
    "get_cached_verification_result",
    "cache_fraud_analysis",
    "get_cached_fraud_analysis",
    "warm_user_cache",
    "check_cache_health",
    "run_cache_maintenance"
]
