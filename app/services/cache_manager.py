"""Cache Manager - Handles response caching with TTL"""
import time
import json
from datetime import datetime

class CacheEntry:
    def __init__(self, key, value, ttl):
        self.key = key
        self.value = value
        self.created_at = time.time()
        self.expires_at = self.created_at + ttl
        self.access_count = 0
    
    def is_expired(self):
        return time.time() > self.expires_at
    
    def access(self):
        self.access_count += 1

class CacheManager:
    def __init__(self, max_size_mb=500, ttl_seconds=3600):
        self.cache = {}
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.ttl_seconds = ttl_seconds
        self.stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0
        }
    
    def _generate_key(self, messages):
        """Generate cache key from conversation history"""
        # Use last user message as key
        for msg in reversed(messages):
            if msg.get('role') == 'user':
                return f"cache_{hash(msg['content'])}"
        return None
    
    def _get_cache_size(self):
        """Calculate total cache size in bytes"""
        total = 0
        for entry in self.cache.values():
            total += len(json.dumps(entry.value))
        return total
    
    def _evict_oldest(self):
        """Evict oldest entry (LRU)"""
        if not self.cache:
            return
        
        oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k].created_at)
        del self.cache[oldest_key]
        self.stats['evictions'] += 1
    
    def put(self, messages, response, metadata=None):
        """Store response in cache"""
        key = self._generate_key(messages)
        if not key:
            return
        
        # Evict if necessary
        while self._get_cache_size() > self.max_size_bytes and self.cache:
            self._evict_oldest()
        
        entry = CacheEntry(key, response, self.ttl_seconds)
        self.cache[key] = entry
    
    def get(self, messages):
        """Retrieve from cache"""
        key = self._generate_key(messages)
        if not key or key not in self.cache:
            self.stats['misses'] += 1
            return None
        
        entry = self.cache[key]
        
        if entry.is_expired():
            del self.cache[key]
            self.stats['misses'] += 1
            return None
        
        entry.access()
        self.stats['hits'] += 1
        return entry.value
    
    def has(self, messages):
        """Check if key exists in cache"""
        return self.get(messages) is not None
    
    def clear(self):
        """Clear all cache entries"""
        count = len(self.cache)
        self.cache.clear()
        return count
    
    def get_stats(self):
        """Get cache statistics"""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'hit_rate': f"{hit_rate:.2f}%",
            'evictions': self.stats['evictions'],
            'entries': len(self.cache),
            'size_bytes': self._get_cache_size(),
            'max_size_bytes': self.max_size_bytes,
            'utilization_percent': f"{(self._get_cache_size() / self.max_size_bytes * 100):.2f}%"
        }
    
    def set_ttl(self, ttl_seconds):
        """Update TTL for new entries"""
        self.ttl_seconds = ttl_seconds
    
    def set_max_size(self, max_size_mb):
        """Update max cache size"""
        self.max_size_bytes = max_size_mb * 1024 * 1024
        # Evict if necessary
        while self._get_cache_size() > self.max_size_bytes and self.cache:
            self._evict_oldest()
