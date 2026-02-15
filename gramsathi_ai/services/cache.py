"""Cache service implementations for GramSathi AI."""

import asyncio
import json
import logging
from typing import Any, Dict, Optional
from datetime import datetime, timedelta
import redis.asyncio as redis
from abc import ABC, abstractmethod

from ..core.interfaces import CacheService
from ..core.config import get_config
from ..core.exceptions import CacheError, ConfigurationError


logger = logging.getLogger(__name__)


class InMemoryCacheService(CacheService):
    """Simple in-memory cache service for development and testing."""
    
    def __init__(self):
        self.config = get_config()
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()
        
        logger.info("In-memory cache service initialized")
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        async with self._lock:
            if key not in self._cache:
                return None
            
            entry = self._cache[key]
            
            # Check if expired
            if entry['expires_at'] and datetime.utcnow() > entry['expires_at']:
                del self._cache[key]
                return None
            
            return entry['value']
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL."""
        try:
            async with self._lock:
                expires_at = None
                if ttl:
                    expires_at = datetime.utcnow() + timedelta(seconds=ttl)
                
                self._cache[key] = {
                    'value': value,
                    'expires_at': expires_at,
                    'created_at': datetime.utcnow()
                }
                
                return True
        except Exception as e:
            logger.error(f"Failed to set cache key {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        value = await self.get(key)
        return value is not None
    
    async def clear_pattern(self, pattern: str) -> int:
        """Clear keys matching pattern."""
        import re
        async with self._lock:
            pattern_re = re.compile(pattern.replace('*', '.*'))
            keys_to_delete = [key for key in self._cache.keys() if pattern_re.match(key)]
            
            for key in keys_to_delete:
                del self._cache[key]
            
            return len(keys_to_delete)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return {
            'total_keys': len(self._cache),
            'memory_usage': 'N/A',  # Would need more complex calculation
            'hit_rate': 'N/A'
        }


class RedisCacheService(CacheService):
    """Redis-based cache service for production use."""
    
    def __init__(self):
        self.config = get_config()
        self._redis: Optional[redis.Redis] = None
        
        logger.info("Redis cache service initialized")
    
    async def _get_redis(self) -> redis.Redis:
        """Get or create Redis connection."""
        if self._redis is None:
            try:
                self._redis = redis.from_url(
                    self.config.database.redis_url,
                    db=self.config.database.redis_db,
                    socket_timeout=self.config.database.redis_timeout,
                    decode_responses=True
                )
                
                # Test connection
                await self._redis.ping()
                logger.info("Redis connection established")
                
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                raise ConfigurationError(f"Redis connection failed: {e}")
        
        return self._redis
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        try:
            redis_client = await self._get_redis()
            value = await redis_client.get(key)
            
            if value is None:
                return None
            
            # Try to deserialize JSON
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                # Return as string if not JSON
                return value
                
        except Exception as e:
            logger.error(f"Failed to get cache key {key}: {e}")
            raise CacheError(f"Cache get operation failed: {e}", cache_key=key, operation="get")
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with optional TTL."""
        try:
            redis_client = await self._get_redis()
            
            # Serialize value
            if isinstance(value, (dict, list)):
                serialized_value = json.dumps(value)
            else:
                serialized_value = str(value)
            
            # Set with TTL
            if ttl:
                await redis_client.setex(key, ttl, serialized_value)
            else:
                await redis_client.set(key, serialized_value)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to set cache key {key}: {e}")
            raise CacheError(f"Cache set operation failed: {e}", cache_key=key, operation="set")
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        try:
            redis_client = await self._get_redis()
            result = await redis_client.delete(key)
            return result > 0
            
        except Exception as e:
            logger.error(f"Failed to delete cache key {key}: {e}")
            raise CacheError(f"Cache delete operation failed: {e}", cache_key=key, operation="delete")
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        try:
            redis_client = await self._get_redis()
            result = await redis_client.exists(key)
            return result > 0
            
        except Exception as e:
            logger.error(f"Failed to check cache key existence {key}: {e}")
            return False
    
    async def clear_pattern(self, pattern: str) -> int:
        """Clear keys matching pattern."""
        try:
            redis_client = await self._get_redis()
            
            # Get all keys matching pattern
            keys = await redis_client.keys(pattern)
            
            if keys:
                deleted = await redis_client.delete(*keys)
                return deleted
            
            return 0
            
        except Exception as e:
            logger.error(f"Failed to clear cache pattern {pattern}: {e}")
            raise CacheError(f"Cache clear pattern operation failed: {e}", operation="clear_pattern")
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        try:
            redis_client = await self._get_redis()
            info = await redis_client.info()
            
            return {
                'total_keys': info.get('db0', {}).get('keys', 0),
                'memory_usage': info.get('used_memory_human', 'N/A'),
                'hit_rate': info.get('keyspace_hits', 0) / max(info.get('keyspace_hits', 0) + info.get('keyspace_misses', 0), 1)
            }
            
        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
            return {'error': str(e)}
    
    async def close(self):
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            self._redis = None
            logger.info("Redis connection closed")


# Factory function for cache service creation
def create_cache_service() -> CacheService:
    """Create cache service instance based on configuration."""
    config = get_config()
    
    # Try Redis first if configured
    if config.database.redis_url and not config.database.redis_url.startswith('redis://localhost'):
        try:
            logger.info("Creating Redis cache service")
            return RedisCacheService()
        except Exception as e:
            logger.warning(f"Failed to create Redis cache service: {e}, falling back to in-memory")
    
    # Fall back to in-memory cache
    logger.info("Creating in-memory cache service")
    return InMemoryCacheService()