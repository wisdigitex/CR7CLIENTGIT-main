#!/usr/bin/env python3
"""
Test script to verify Railway PostgreSQL setup will work
"""

import os
import json
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_config():
    """Test if the bot configuration is correct for Railway"""
    print("🔍 Testing Railway Configuration...")
    
    # Check if config.json exists
    if not os.path.exists('config.json'):
        print("❌ config.json not found!")
        return False
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Check required settings
    required_settings = [
        'TELEGRAM_BOT_TOKEN',
        'TELEGRAM_GROUP_ID', 
        'SOLANA_RPC',
        'WALLET_PRIVATE_KEY',
        'TOKEN_MINT',
        'RECEIVER_WALLET_ADDRESS'
    ]
    
    missing_settings = []
    for setting in required_settings:
        if setting not in config:
            missing_settings.append(setting)
    
    if missing_settings:
        print(f"❌ Missing settings: {', '.join(missing_settings)}")
        return False
    
    # Check database storage setting
    use_database = config.get('USE_DATABASE_STORAGE', False)
    if use_database:
        print("✅ USE_DATABASE_STORAGE is enabled")
    else:
        print("⚠️ USE_DATABASE_STORAGE is disabled - will use file storage only")
    
    print("✅ Configuration looks good!")
    return True

def test_postgresql_imports():
    """Test if PostgreSQL libraries are available"""
    print("\n🔍 Testing PostgreSQL Libraries...")
    
    try:
        import psycopg2
        print("✅ psycopg2 library available")
    except ImportError:
        print("❌ psycopg2 not installed!")
        print("💡 Add 'psycopg2-binary==2.9.7' to requirements.txt")
        return False
    
    try:
        from postgresql_storage import PostgreSQLStorage
        print("✅ PostgreSQL storage module available")
    except ImportError:
        print("❌ PostgreSQL storage module not found!")
        return False
    
    print("✅ All PostgreSQL libraries available!")
    return True

def test_storage_fallback():
    """Test that file storage fallback works"""
    print("\n🔍 Testing File Storage Fallback...")
    
    try:
        from postgresql_storage import save_data, load_data
        
        # Test save
        test_data = {"test": "data", "timestamp": "2025-10-06"}
        save_result = save_data("test_key", test_data)
        
        if save_result:
            print("✅ File storage save works")
        else:
            print("❌ File storage save failed")
            return False
        
        # Test load
        loaded_data = load_data("test_key")
        if loaded_data == test_data:
            print("✅ File storage load works")
        else:
            print("❌ File storage load failed")
            return False
        
        print("✅ File storage fallback working correctly!")
        return True
        
    except Exception as e:
        print(f"❌ File storage test failed: {e}")
        return False

def create_railway_verification():
    """Create a verification script for Railway deployment"""
    print("\n📝 Creating Railway verification script...")
    
    verification_script = '''#!/usr/bin/env python3
"""
Railway Deployment Verification Script
Run this after deploying to Railway to verify everything is working
"""

import os
import json
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def verify_railway_deployment():
    """Verify Railway deployment is working correctly"""
    print("🚂 Railway Deployment Verification")
    print("=" * 50)
    
    # Check environment variables
    print("\\n1️⃣ Checking Environment Variables...")
    db_url = os.getenv('DATABASE_URL')
    if db_url:
        print(f"✅ DATABASE_URL found: {db_url[:20]}...")
    else:
        print("❌ DATABASE_URL not found!")
        return False
    
    # Check PostgreSQL connection
    print("\\n2️⃣ Testing PostgreSQL Connection...")
    try:
        from postgresql_storage import get_storage_status
        status = get_storage_status()
        
        if status['postgres_connected']:
            print("✅ PostgreSQL connected successfully!")
            print(f"📊 Storage status: {status['status']}")
            if 'records_count' in status:
                print(f"📊 Records in database: {status['records_count']}")
        else:
            print("❌ PostgreSQL not connected!")
            print(f"📊 Storage status: {status['status']}")
            return False
            
    except Exception as e:
        print(f"❌ PostgreSQL test failed: {e}")
        return False
    
    # Test bot initialization
    print("\\n3️⃣ Testing Bot Initialization...")
    try:
        from real_monitoring_bot import RealMonitoringBot
        bot = RealMonitoringBot()
        print("✅ Bot initialized successfully!")
        
        # Check transaction count
        tx_count = len(bot._seen_transactions_detailed)
        print(f"📊 Loaded {tx_count} transaction records")
        
    except Exception as e:
        print(f"❌ Bot initialization failed: {e}")
        return False
    
    print("\\n🎉 Railway deployment verification PASSED!")
    print("✅ Your bot is ready to process transactions!")
    return True

if __name__ == "__main__":
    verify_railway_deployment()
'''
    
    with open('verify_railway.py', 'w') as f:
        f.write(verification_script)
    
    print("✅ Created verify_railway.py")
    print("💡 Run this script after deploying to Railway to verify everything works")

def main():
    """Main function"""
    print("🚂 Railway PostgreSQL Setup Test")
    print("=" * 50)
    
    # Run all tests
    config_ok = test_config()
    imports_ok = test_postgresql_imports()
    storage_ok = test_storage_fallback()
    
    # Create verification script
    create_railway_verification()
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 TEST SUMMARY:")
    print(f"Configuration: {'✅ PASS' if config_ok else '❌ FAIL'}")
    print(f"PostgreSQL Libraries: {'✅ PASS' if imports_ok else '❌ FAIL'}")
    print(f"File Storage Fallback: {'✅ PASS' if storage_ok else '❌ FAIL'}")
    
    if config_ok and imports_ok and storage_ok:
        print("\n🎉 All tests passed! Ready for Railway deployment.")
        print("\n📋 NEXT STEPS:")
        print("1. Follow instructions in RAILWAY_SETUP_STEPS.md")
        print("2. Set DATABASE_URL in Railway environment variables")
        print("3. Redeploy your service")
        print("4. Run: python3 verify_railway.py (on Railway)")
    else:
        print("\n⚠️ Some tests failed. Fix the issues above before deploying.")

if __name__ == "__main__":
    main()
