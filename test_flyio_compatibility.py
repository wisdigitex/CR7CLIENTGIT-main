#!/usr/bin/env python3
"""
Test script to verify Fly.io compatibility of the CR7 Token Bot
"""

import sys
import os
import json
from datetime import datetime

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from fly_utils import get_environment_info, load_json_file, save_json_file
    print("✅ fly_utils import successful")
except ImportError as e:
    print(f"❌ fly_utils import failed: {e}")
    sys.exit(1)

def test_environment_detection():
    """Test environment detection"""
    print("\n🌍 Environment Detection Test:")
    print("-" * 40)
    
    env_info = get_environment_info()
    for key, value in env_info.items():
        print(f"  {key}: {value}")
    
    if env_info['is_fly']:
        print("✅ Running on Fly.io")
    else:
        print("✅ Running locally")

def test_storage_system():
    """Test the storage system"""
    print("\n💾 Storage System Test:")
    print("-" * 40)
    
    # Test data
    test_transactions = [
        "5K2F8h3Nm9Qx7YpLcRtBvN4HjM6PqWs1DeGfUo8rTz3AcVbNx",
        "3H9mKpQ2Rt9FwNb5LxYc8DsE3JvPaUo1MzXgBi6TkV4QnCr",
        "8F2N1pL4Mx7YcQs9DtE6JvPaUo3KzXgBi2TkV5QnCr8H1G"
    ]
    
    test_users = [
        "7hGmKpQ2Rt9FwNb5LxYc8DsE3JvPaUo1MzXgBi6TkV4QnCr2H",
        "9F3L1qP5Nx8ZdRt2ExG7KwQaVp4LzYhCj3UlW6RoDs9I2J",
        "4G8N2sM6Py1XeUw5CtF9LvRbXp7MaZjDk4VmY8SpEr3K6L"
    ]
    
    # Test saving
    print("  📤 Testing save operations...")
    save_result1 = save_json_file('test_transactions.json', test_transactions)
    save_result2 = save_json_file('test_users.json', test_users)
    
    if save_result1 and save_result2:
        print("  ✅ Save operations successful")
    else:
        print("  ❌ Save operations failed")
        return False
    
    # Test loading
    print("  📥 Testing load operations...")
    loaded_transactions = load_json_file('test_transactions.json', [])
    loaded_users = load_json_file('test_users.json', [])
    
    if loaded_transactions == test_transactions and loaded_users == test_users:
        print("  ✅ Load operations successful")
        print(f"  📊 Loaded {len(loaded_transactions)} transactions, {len(loaded_users)} users")
    else:
        print("  ❌ Load operations failed")
        return False
    
    # Test loading non-existent file
    print("  📥 Testing missing file handling...")
    missing_data = load_json_file('non_existent.json', ['default'])
    if missing_data == ['default']:
        print("  ✅ Missing file handling successful")
    else:
        print("  ❌ Missing file handling failed")
        return False
    
    # Cleanup
    try:
        os.remove('test_transactions.json')
        os.remove('test_users.json')
        print("  🧹 Test files cleaned up")
    except:
        pass
    
    return True

def test_config_loading():
    """Test config loading compatibility"""
    print("\n⚙️ Config Loading Test:")
    print("-" * 40)
    
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        required_fields = [
            'TELEGRAM_BOT_TOKEN',
            'TELEGRAM_GROUP_ID', 
            'TOKEN_MINT',
            'SOLANA_RPC'
        ]
        
        missing_fields = []
        for field in required_fields:
            if field not in config:
                missing_fields.append(field)
        
        if missing_fields:
            print(f"  ❌ Missing config fields: {missing_fields}")
            return False
        else:
            print("  ✅ All required config fields present")
            print(f"  📊 Config contains {len(config)} fields")
            return True
            
    except FileNotFoundError:
        print("  ❌ config.json not found")
        return False
    except json.JSONDecodeError as e:
        print(f"  ❌ Invalid JSON in config.json: {e}")
        return False

def test_bot_imports():
    """Test that bot dependencies can be imported"""
    print("\n📦 Dependency Test:")
    print("-" * 40)
    
    dependencies = [
        ('requests', 'HTTP requests'),
        ('json', 'JSON handling'),
        ('asyncio', 'Async operations'),
        ('logging', 'Logging'),
        ('datetime', 'Date/time operations')
    ]
    
    for module, description in dependencies:
        try:
            __import__(module)
            print(f"  ✅ {module} - {description}")
        except ImportError:
            print(f"  ❌ {module} - {description} (MISSING)")
            return False
    
    # Test optional Solana dependencies
    optional_deps = [
        ('solana', 'Solana SDK'),
        ('telegram', 'Telegram Bot API'),
        ('base58', 'Base58 encoding'),
        ('pytz', 'Timezone handling')
    ]
    
    print("\n  Optional dependencies:")
    for module, description in optional_deps:
        try:
            __import__(module)
            print(f"  ✅ {module} - {description}")
        except ImportError:
            print(f"  ⚠️  {module} - {description} (Optional, install if needed)")
    
    return True

def main():
    """Run all tests"""
    print("🧪 CR7 Token Bot - Fly.io Compatibility Test")
    print("=" * 50)
    
    tests = [
        ("Environment Detection", test_environment_detection),
        ("Storage System", test_storage_system),
        ("Config Loading", test_config_loading),
        ("Bot Dependencies", test_bot_imports)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            if result or result is None:  # None means test ran but didn't return status
                passed += 1
        except Exception as e:
            print(f"\n❌ {test_name} failed with error: {e}")
    
    print("\n" + "=" * 50)
    print(f"🎯 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All tests passed! Bot is ready for Fly.io deployment")
        print("\n🚀 Next steps:")
        print("1. Install Fly.io CLI: https://fly.io/docs/hands-on/install-flyctl/")
        print("2. Run: flyctl auth login")
        print("3. Run: ./deploy_flyio.bat (Windows) or ./deploy_flyio.sh (Linux/Mac)")
    else:
        print("❌ Some tests failed. Please fix issues before deployment")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())