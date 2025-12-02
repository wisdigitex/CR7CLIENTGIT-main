#!/usr/bin/env python3
"""
Railway-compatible storage utilities for CR7 Token Bot
Replaces fly_utils with standard Python file operations
"""

import json
import os
import logging
from datetime import datetime
from typing import Any, Dict, List, Union

logger = logging.getLogger(__name__)

def load_json_file(filename: str, default: Any = None) -> Any:
    """
    Load data from a JSON file
    
    Args:
        filename: Name of the JSON file to load
        default: Default value to return if file doesn't exist
        
    Returns:
        Loaded data or default value
    """
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.debug(f"✅ Loaded {filename}: {len(data) if isinstance(data, (list, dict)) else 'data'} items")
                return data
        else:
            logger.debug(f"📁 File {filename} doesn't exist, returning default")
            return default
    except json.JSONDecodeError as e:
        logger.error(f"❌ Invalid JSON in {filename}: {e}")
        return default
    except Exception as e:
        logger.error(f"❌ Error loading {filename}: {e}")
        return default

def save_json_file(filename: str, data: Any) -> bool:
    """
    Save data to a JSON file
    
    Args:
        filename: Name of the JSON file to save
        data: Data to save
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Create directory if it doesn't exist
        directory = os.path.dirname(filename)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        
        # Save data with proper formatting and explicit flushing
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()  # Explicitly flush to disk
            os.fsync(f.fileno())  # Force OS to write to disk
        
        logger.debug(f"💾 Saved {filename}: {len(data) if isinstance(data, (list, dict)) else 'data'} items")
        return True
    except Exception as e:
        logger.error(f"❌ Error saving {filename}: {e}")
        return False

def get_environment_info() -> Dict[str, str]:
    """
    Get environment information (Railway-compatible)
    
    Returns:
        Dictionary with environment details
    """
    env_info = {
        "platform": "Railway",
        "python_version": os.sys.version,
        "working_directory": os.getcwd(),
        "timestamp": datetime.now().isoformat()
    }
    
    # Add Railway-specific environment variables if available
    railway_vars = [
        "RAILWAY_ENVIRONMENT",
        "RAILWAY_PROJECT_NAME", 
        "RAILWAY_PROJECT_ID",
        "RAILWAY_DEPLOYMENT_ID",
        "RAILWAY_REPLICA_ID"
    ]
    
    for var in railway_vars:
        value = os.environ.get(var)
        if value:
            env_info[var.lower()] = value
    
    return env_info

def ensure_data_directory() -> str:
    """
    Ensure data directory exists for storing persistent files
    
    Returns:
        Path to data directory
    """
    data_dir = "data"
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)
        logger.info(f"📁 Created data directory: {data_dir}")
    return data_dir

def get_file_path(filename: str, use_data_dir: bool = True) -> str:
    """
    Get full file path, optionally in data directory
    
    Args:
        filename: Name of the file
        use_data_dir: Whether to put file in data directory
        
    Returns:
        Full file path
    """
    if use_data_dir:
        data_dir = ensure_data_directory()
        return os.path.join(data_dir, filename)
    return filename

class RailwayStorage:
    """
    Railway-compatible storage class for managing bot data
    """
    
    def __init__(self, use_data_dir: bool = True):
        """
        Initialize Railway storage
        
        Args:
            use_data_dir: Whether to store files in data/ subdirectory
        """
        self.use_data_dir = use_data_dir
        if use_data_dir:
            ensure_data_directory()
        
        logger.info("🚂 Railway storage initialized")
    
    def load_processed_transactions(self) -> set:
        """Load processed transaction signatures"""
        filename = get_file_path('processed_transactions.json', self.use_data_dir)
        transactions = load_json_file(filename, [])
        return set(transactions)
    
    def save_processed_transactions(self, transactions: set) -> bool:
        """Save processed transaction signatures"""
        filename = get_file_path('processed_transactions.json', self.use_data_dir)
        return save_json_file(filename, list(transactions))
    
    def load_user_data(self) -> Dict:
        """Load user data (airdrops, purchases, etc.)"""
        filename = get_file_path('user_data.json', self.use_data_dir)
        return load_json_file(filename, {})
    
    def save_user_data(self, user_data: Dict) -> bool:
        """Save user data"""
        filename = get_file_path('user_data.json', self.use_data_dir)
        return save_json_file(filename, user_data)
    
    def load_seen_transactions(self) -> List:
        """Load seen transaction signatures (legacy compatibility)"""
        filename = get_file_path('seen_transactions.json', self.use_data_dir)
        return load_json_file(filename, [])
    
    def save_seen_transactions(self, transactions: List) -> bool:
        """Save seen transaction signatures (legacy compatibility)"""
        filename = get_file_path('seen_transactions.json', self.use_data_dir)
        return save_json_file(filename, transactions)
    
    def load_airdrop_users(self) -> List:
        """Load airdrop users (legacy compatibility)"""
        filename = get_file_path('airdrop_users.json', self.use_data_dir)
        return load_json_file(filename, [])
    
    def save_airdrop_users(self, users: List) -> bool:
        """Save airdrop users (legacy compatibility)"""
        filename = get_file_path('airdrop_users.json', self.use_data_dir)
        return save_json_file(filename, users)
    
    def get_storage_info(self) -> Dict:
        """Get storage information and stats"""
        info = get_environment_info()
        
        # Add file stats if data directory exists
        if self.use_data_dir:
            data_dir = get_file_path('', self.use_data_dir)
            if os.path.exists(data_dir):
                files = os.listdir(data_dir)
                info['data_files'] = files
                info['data_file_count'] = len(files)
        
        return info

# Create global storage instance for backward compatibility
railway_storage = RailwayStorage()

# Backward compatibility functions (same interface as fly_utils)
def load_processed_transactions() -> set:
    """Load processed transactions (backward compatibility)"""
    return railway_storage.load_processed_transactions()

def save_processed_transactions(transactions: set) -> bool:
    """Save processed transactions (backward compatibility)"""
    return railway_storage.save_processed_transactions(transactions)

if __name__ == "__main__":
    # Test Railway storage functionality
    print("🚂 Testing Railway Storage...")
    
    # Test basic file operations
    test_data = {"test": "data", "timestamp": datetime.now().isoformat()}
    
    print("📝 Testing save/load...")
    success = save_json_file("test_railway.json", test_data)
    if success:
        loaded_data = load_json_file("test_railway.json")
        if loaded_data == test_data:
            print("✅ Basic file operations work!")
        else:
            print("❌ Data mismatch")
    else:
        print("❌ Save failed")
    
    # Test storage class
    print("📦 Testing storage class...")
    storage = RailwayStorage()
    
    # Test transaction storage
    test_transactions = {"tx1", "tx2", "tx3"}
    storage.save_processed_transactions(test_transactions)
    loaded_transactions = storage.load_processed_transactions()
    
    if loaded_transactions == test_transactions:
        print("✅ Transaction storage works!")
    else:
        print("❌ Transaction storage failed")
    
    # Show environment info
    env_info = get_environment_info()
    print(f"🌍 Environment: {env_info['platform']}")
    
    # Cleanup
    try:
        os.remove("test_railway.json")
        print("🧹 Test cleanup complete")
    except:
        pass
    
    print("🎯 Railway storage ready!")