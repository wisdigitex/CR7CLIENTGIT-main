#!/usr/bin/env python3
"""
Fly.io deployment utilities for CR7 Token Bot
"""

import os
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_storage_path():
    """Get the appropriate storage path for the current environment"""
    if os.path.exists('/app/data'):
        # Running on Fly.io with volume
        return '/app/data'
    else:
        # Running locally
        return '.'

def ensure_storage_directory():
    """Ensure storage directory exists"""
    storage_path = get_storage_path()
    if not os.path.exists(storage_path):
        os.makedirs(storage_path)
        logger.info(f"Created storage directory: {storage_path}")
    return storage_path

def get_file_path(filename):
    """Get full path for a storage file"""
    return os.path.join(get_storage_path(), filename)

def load_json_file(filename, default=None):
    """Load JSON file from storage with fallback"""
    try:
        filepath = get_file_path(filename)
        with open(filepath, 'r') as f:
            data = json.load(f)
            logger.info(f"Loaded {filename}: {len(data) if isinstance(data, list) else 'N/A'} items")
            return data
    except FileNotFoundError:
        logger.info(f"File {filename} not found, using default")
        return default or []
    except Exception as e:
        logger.error(f"Error loading {filename}: {e}")
        return default or []

def save_json_file(filename, data):
    """Save JSON file to storage"""
    try:
        ensure_storage_directory()
        filepath = get_file_path(filename)
        with open(filepath, 'w') as f:
            json.dump(data, f)
        logger.debug(f"Saved {filename}: {len(data) if isinstance(data, list) else 'N/A'} items")
        return True
    except Exception as e:
        logger.error(f"Error saving {filename}: {e}")
        return False

def check_fly_environment():
    """Check if running on Fly.io"""
    return bool(os.environ.get('FLY_APP_NAME'))

def get_environment_info():
    """Get information about the current environment"""
    info = {
        "is_fly": check_fly_environment(),
        "storage_path": get_storage_path(),
        "app_name": os.environ.get('FLY_APP_NAME', 'local'),
        "region": os.environ.get('FLY_REGION', 'local'),
        "machine_id": os.environ.get('FLY_MACHINE_ID', 'local')
    }
    return info

if __name__ == "__main__":
    # Test the utilities
    info = get_environment_info()
    print("=" * 50)
    print("🚀 Fly.io Environment Check")
    print("=" * 50)
    for key, value in info.items():
        print(f"{key}: {value}")
    
    # Test storage
    print("\n📁 Storage Test:")
    storage_path = ensure_storage_directory()
    print(f"Storage path: {storage_path}")
    
    # Test file operations
    test_data = ["test1", "test2", "test3"]
    if save_json_file("test.json", test_data):
        loaded_data = load_json_file("test.json")
        print(f"Saved and loaded: {loaded_data}")
        
        # Cleanup
        try:
            os.remove(get_file_path("test.json"))
            print("Test file cleaned up")
        except:
            pass