#!/usr/bin/env python3
"""
Test Railway compatibility for the CR7 bot
"""

import sys
import os

def test_railway_imports():
    """Test that Railway utilities import correctly"""
    print("🚂 Testing Railway Imports...")
    print("-" * 40)
    
    try:
        from railway_utils import load_json_file, save_json_file, get_environment_info
        print("✅ Railway utilities imported successfully")
        
        # Test environment info
        env_info = get_environment_info()
        print(f"📍 Platform: {env_info['platform']}")
        print(f"🐍 Python: {env_info['python_version'].split()[0]}")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False

def test_bot_railway_compatibility():
    """Test that the bot loads with Railway utilities"""
    print("\n🤖 Testing Bot Railway Compatibility...")
    print("-" * 40)
    
    try:
        # Test that bot can import Railway utilities
        from real_monitoring_bot import RealMonitoringBot
        print("✅ Bot imports Railway utilities successfully")
        
        # Test bot initialization (config loading)
        bot = RealMonitoringBot()
        print("✅ Bot initializes with Railway storage")
        
        # Test that storage methods exist
        if hasattr(bot, '_load_persistent_data') and hasattr(bot, '_save_persistent_data'):
            print("✅ Bot has Railway storage methods")
        else:
            print("❌ Bot missing storage methods")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ Bot compatibility test failed: {e}")
        return False

def main():
    """Run Railway compatibility tests"""
    print("🚀 CR7 Bot - Railway Compatibility Test")
    print("=" * 50)
    
    tests = [
        ("Railway Imports", test_railway_imports),
        ("Bot Compatibility", test_bot_railway_compatibility)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} - PASSED")
            else:
                print(f"❌ {test_name} - FAILED")
        except Exception as e:
            print(f"❌ {test_name} - ERROR: {e}")
    
    print("\n" + "=" * 50)
    print(f"🎯 Railway Compatibility: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ Your bot is Railway-ready!")
        print("\n🚂 Deployment Steps:")
        print("1. Push code to GitHub")
        print("2. Connect Railway to your repo")
        print("3. Railway auto-deploys your bot!")
        print("4. Monitor via Railway dashboard")
    else:
        print("❌ Some compatibility issues found")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())