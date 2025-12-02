#!/usr/bin/env python3
"""
Database storage utilities for persistent data that survives deployments
"""

import os
import logging
import json
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

# Database storage options
DATABASE_PROVIDERS = {
    'railway': 'DATABASE_URL',  # Railway PostgreSQL
    'supabase': 'SUPABASE_URL', # Supabase PostgreSQL  
    'mongodb': 'MONGODB_URL',   # MongoDB Atlas
    'redis': 'REDIS_URL'        # Redis Cloud
}

def save_to_database(key: str, data: Any, provider: str = 'railway'):
    """Save data to database instead of local file"""
    try:
        if provider == 'railway' and os.getenv('DATABASE_URL'):
            # Use Railway PostgreSQL
            return save_to_postgresql(key, data)
        elif provider == 'redis' and os.getenv('REDIS_URL'):
            # Use Redis for fast key-value storage
            return save_to_redis(key, data)
        else:
            # Fallback to file storage
            logger.warning(f"No database configured, falling back to file storage")
            return save_to_file(key, data)
    except Exception as e:
        logger.error(f"Database save failed: {e}")
        # Always fallback to file storage
        return save_to_file(key, data)

def load_from_database(key: str, default: Any = None, provider: str = 'railway'):
    """Load data from database"""
    try:
        if provider == 'railway' and os.getenv('DATABASE_URL'):
            return load_from_postgresql(key, default)
        elif provider == 'redis' and os.getenv('REDIS_URL'):
            return load_from_redis(key, default)
        else:
            return load_from_file(key, default)
    except Exception as e:
        logger.error(f"Database load failed: {e}")
        return load_from_file(key, default)

def save_to_postgresql(key: str, data: Any):
    """Save to PostgreSQL database"""
    # Implementation for PostgreSQL
    pass

def load_from_postgresql(key: str, default: Any):
    """Load from PostgreSQL database"""
    # Implementation for PostgreSQL
    pass

def save_to_file(key: str, data: Any):
    """Fallback file storage"""
    filename = f"{key}.json"
    with open(filename, 'w') as f:
        json.dump(data, f)

def load_from_file(key: str, default: Any):
    """Fallback file loading"""
    filename = f"{key}.json"
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except:
        return default