#!/usr/bin/env python3
"""
Test PostgreSQL storage setup
"""

import os
from postgresql_storage import get_storage_status, save_data, load_data

def test_storage():
    print("🧪 Testing PostgreSQL Storage Setup...")
    
    # Check status
    status = get_storage_status()
    print(f"\n📊 Storage Status:")
    for key, value in status.items():
        print(f"  {key}: {value}")
    
    # Test save/load
    print(f"\n🔄 Testing Save/Load...")
    test_data = {"test": "data", "timestamp": "2025-09-18"}
    
    # Save test data
    success = save_data("test_key", test_data)
    print(f"  Save result: {'✅ Success' if success else '❌ Failed'}")
    
    # Load test data
    loaded = load_data("test_key", {})
    print(f"  Load result: {'✅ Success' if loaded == test_data else '❌ Failed'}")
    print(f"  Loaded data: {loaded}")
    
    print(f"\n🎯 Setup Complete!")
    if status['postgres_connected']:
        print("✅ PostgreSQL is working - your data will survive all deployments!")
    else:
        print("📁 Using file fallback - data will be lost on deployments")
        print("💡 Add PostgreSQL database to Railway to enable permanent storage")

if __name__ == "__main__":
    test_storage()