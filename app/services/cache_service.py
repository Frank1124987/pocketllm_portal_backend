"""
Cache Service - Handles caching for API responses and model inference
Supports both in-memory and Redis backends
"""
import hashlib
import json
import time
from typing import Any, Optional, Dict
from datetime import datetime, timedelta

class CacheService:
    """
    Multi-level cache service with TTL support
    
    Features:
    - In-memory LRU cache
    - Configurable TTL
    - Cache statistics
    - Key namespacing
    - Automatic expiration
    """
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        """
        Initialize cache service
        
        Args:
            max_size: Maximum number of items in cache
            default_ttl: Default time-to-live in seconds
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.max_size = max_size
        self.default_ttl = default_ttl
        
        # Statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'evictions': 0,
            'expirations': 0
        }
        
        print(f"✓ Cache initialized (max_size={max_size}, default_ttl={default_ttl}s)")
    
    def _generate_key(self, namespace: str, key: str) -> str:
        """Generate namespaced cache key"""
        return f"{namespace}:{key}"
    
    def _hash_key(self, data: Any) -> str:
        """Generate hash from data for cache key"""
        if isinstance(data, (dict, list)):
            data_str = json.dumps(data, sort_keys=True)
        else:
            data_str = str(data)
        return hashlib.sha256(data_str.encode()).hexdigest()[:16]
    
    def _is_expired(self, entry: Dict[str, Any]) -> bool:
        """Check if cache entry is expired"""
        return time.time() > entry['expires_at']
    
    def _evict_if_needed(self):
        """Evict oldest entries if cache is full"""
        if len(self.cache) >= self.max_size:
            # Remove oldest entry (LRU)
            oldest_key = min(self.cache.keys(), 
                           key=lambda k: self.cache[k]['accessed_at'])
            del self.cache[oldest_key]
            self.stats['evictions'] += 1
    
    def _cleanup_expired(self):
        """Remove expired entries"""
        expired_keys = [
            key for key, entry in self.cache.items()
            if self._is_expired(entry)
        ]
        for key in expired_keys:
            del self.cache[key]
            self.stats['expirations'] += 1
    
    def get(self, namespace: str, key: str) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            namespace: Cache namespace (e.g., 'inference', 'session')
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        cache_key = self._generate_key(namespace, key)
        
        if cache_key not in self.cache:
            self.stats['misses'] += 1
            return None
        
        entry = self.cache[cache_key]
        
        # Check expiration
        if self._is_expired(entry):
            del self.cache[cache_key]
            self.stats['misses'] += 1
            self.stats['expirations'] += 1
            return None
        
        # Update access time (LRU)
        entry['accessed_at'] = time.time()
        self.stats['hits'] += 1
        
        return entry['value']
    
    def set(self, namespace: str, key: str, value: Any, ttl: Optional[int] = None):
        """
        Set value in cache
        
        Args:
            namespace: Cache namespace
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (uses default if None)
        """
        cache_key = self._generate_key(namespace, key)
        ttl = ttl if ttl is not None else self.default_ttl
        
        # Evict if needed
        self._evict_if_needed()
        
        # Store with metadata
        self.cache[cache_key] = {
            'value': value,
            'created_at': time.time(),
            'accessed_at': time.time(),
            'expires_at': time.time() + ttl,
            'ttl': ttl
        }
        
        self.stats['sets'] += 1
    
    def delete(self, namespace: str, key: str) -> bool:
        """
        Delete value from cache
        
        Args:
            namespace: Cache namespace
            key: Cache key
            
        Returns:
            True if deleted, False if not found
        """
        cache_key = self._generate_key(namespace, key)
        
        if cache_key in self.cache:
            del self.cache[cache_key]
            self.stats['deletes'] += 1
            return True
        
        return False
    
    def clear_namespace(self, namespace: str):
        """Clear all entries in a namespace"""
        keys_to_delete = [
            key for key in self.cache.keys()
            if key.startswith(f"{namespace}:")
        ]
        for key in keys_to_delete:
            del self.cache[key]
            self.stats['deletes'] += 1
    
    def clear_all(self):
        """Clear entire cache"""
        count = len(self.cache)
        self.cache.clear()
        self.stats['deletes'] += count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'entries': len(self.cache),
            'max_size': self.max_size,
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'hit_rate': f"{hit_rate:.2f}%",
            'sets': self.stats['sets'],
            'deletes': self.stats['deletes'],
            'evictions': self.stats['evictions'],
            'expirations': self.stats['expirations']
        }
    
    def cleanup(self):
        """Manual cleanup of expired entries"""
        self._cleanup_expired()
    
    # Convenience methods for inference caching
    
    def cache_inference(self, messages: list, response: str, ttl: int = 3600):
        """
        Cache inference response based on conversation history
        
        Args:
            messages: Conversation history
            response: Model response
            ttl: Time-to-live in seconds
        """
        # Generate key from last user message
        key = self._hash_key(messages)
        self.set('inference', key, {
            'messages': messages,
            'response': response,
            'timestamp': datetime.now().isoformat()
        }, ttl)
    
    def get_cached_inference(self, messages: list) -> Optional[str]:
        """
        Get cached inference response
        
        Args:
            messages: Conversation history
            
        Returns:
            Cached response or None
        """
        key = self._hash_key(messages)
        cached = self.get('inference', key)
        
        if cached:
            return cached['response']
        
        return None
    
    # Session caching methods
    
    def cache_session(self, session_id: str, session_data: Dict, ttl: int = 1800):
        """Cache session data"""
        self.set('session', session_id, session_data, ttl)
    
    def get_cached_session(self, session_id: str) -> Optional[Dict]:
        """Get cached session data"""
        return self.get('session', session_id)
    
    def invalidate_session(self, session_id: str):
        """Invalidate cached session"""
        self.delete('session', session_id)
    
    # User data caching
    
    def cache_user(self, user_id: str, user_data: Dict, ttl: int = 3600):
        """Cache user profile data"""
        self.set('user', user_id, user_data, ttl)
    
    def get_cached_user(self, user_id: str) -> Optional[Dict]:
        """Get cached user data"""
        return self.get('user', user_id)
    
    def invalidate_user(self, user_id: str):
        """Invalidate cached user data"""
        self.delete('user', user_id)