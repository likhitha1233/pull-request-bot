"""
Simple model caching system to avoid reloading
"""

import os
import pickle
import hashlib
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class ModelCache:
    """Simple file-based model cache"""
    
    def __init__(self, cache_dir: str = "./model_cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
    
    def get_cache_key(self, model_name: str) -> str:
        """Generate cache key for model"""
        return hashlib.md5(model_name.encode()).hexdigest()
    
    def is_cached(self, model_name: str) -> bool:
        """Check if model is cached"""
        cache_key = self.get_cache_key(model_name)
        cache_file = self.cache_dir / f"{cache_key}.cache"
        return cache_file.exists()
    
    def get_cache_info(self, model_name: str) -> dict:
        """Get cache information"""
        cache_key = self.get_cache_key(model_name)
        cache_file = self.cache_dir / f"{cache_key}.cache"
        
        if cache_file.exists():
            return {
                "cached": True,
                "path": str(cache_file),
                "size": cache_file.stat().st_size
            }
        return {"cached": False}

# Global cache instance
_model_cache = None

def get_model_cache() -> ModelCache:
    """Get global model cache instance"""
    global _model_cache
    if _model_cache is None:
        _model_cache = ModelCache()
    return _model_cache
