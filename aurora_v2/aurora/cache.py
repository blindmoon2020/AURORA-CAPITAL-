"""Redis caching layer."""
from __future__ import annotations

import json
import time
from typing import Any, Optional, Dict

class RedisCache:
    """Simple Redis cache with fallback to in-memory."""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self._memory_cache: Dict[str, tuple[Any, float]] = {}
        self._ttl = 300  # 5 minutes
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if key in self._memory_cache:
            value, expires = self._memory_cache[key]
            if time.time() < expires:
                return value
            del self._memory_cache[key]
        
        try:
            import redis
            r = redis.Redis.from_url(self.redis_url)
            data = r.get(key)
            if data:
                return json.loads(data)
        except Exception:
            pass
        
        return None
    
    def set(self, key: str, value: Any, ttl: int = None) -> None:
        """Set value in cache."""
        expires = time.time() + (ttl or self._ttl)
        self._memory_cache[key] = (value, expires)
        
        try:
            import redis
            r = redis.Redis.from_url(self.redis_url)
            r.setex(key, ttl or self._ttl, json.dumps(value))
        except Exception:
            pass
    
    def delete(self, key: str) -> None:
        """Delete key from cache."""
        self._memory_cache.pop(key, None)
        try:
            import redis
            r = redis.Redis.from_url(self.redis_url)
            r.delete(key)
        except Exception:
            pass

CACHE = RedisCache()
