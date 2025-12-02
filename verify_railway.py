#!/usr/bin/env python3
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
    print("\n1️⃣ Checking Environment Variables...")
    db_url = os.getenv('DATABASE_URL')
    if db_url:
        print(f"✅ DATABASE_URL found: {db_url[:20]}...")
    else:
        print("❌ DATABASE_URL not found!")
        return False
    
    # Check PostgreSQL connection
    print("\n2️⃣ Testing PostgreSQL Connection...")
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
    print("\n3️⃣ Testing Bot Initialization...")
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
    
    print("\n🎉 Railway deployment verification PASSED!")
    print("✅ Your bot is ready to process transactions!")
    return True

if __name__ == "__main__":
    verify_railway_deployment()
