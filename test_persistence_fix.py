#!/usr/bin/env python3
"""
Test script to verify that seen_transactions persistence is working correctly
"""

import json
import os
import sys
from datetime import datetime

def test_file_persistence():
    """Test that files are saved and loaded correctly"""
    print("🧪 Testing File Persistence")
    print("=" * 50)
    
    # Test data
    test_transactions = {
        "test_sig_1": {
            "received_signature": "test_sig_1",
            "sol_amount": 1.5,
            "wallet_address": "test_wallet_1",
            "status": "completed",
            "sender_signature": "test_proof_1",
            "timestamp": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat()
        },
        "test_sig_2": {
            "received_signature": "test_sig_2", 
            "sol_amount": 2.0,
            "wallet_address": "test_wallet_2",
            "status": "completed",
            "sender_signature": "test_proof_2",
            "timestamp": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat()
        }
    }
    
    # Save test data
    print("1️⃣ Saving test transactions...")
    with open('seen_transactions.json', 'w') as f:
        json.dump(test_transactions, f, indent=2)
    print(f"✅ Saved {len(test_transactions)} transactions to file")
    
    # Load test data
    print("\n2️⃣ Loading test transactions...")
    with open('seen_transactions.json', 'r') as f:
        loaded_transactions = json.load(f)
    print(f"✅ Loaded {len(loaded_transactions)} transactions from file")
    
    # Verify data integrity
    print("\n3️⃣ Verifying data integrity...")
    if loaded_transactions == test_transactions:
        print("✅ Data integrity verified - files work correctly")
        return True
    else:
        print("❌ Data integrity failed - files not working")
        return False

def test_bot_integration():
    """Test the bot's save/load functions"""
    print("\n🤖 Testing Bot Integration")
    print("=" * 50)
    
    try:
        # Import bot functions
        from real_monitoring_bot import RealMonitoringBot
        
        # Create test config
        test_config = {
            "TELEGRAM_BOT_TOKEN": "test_token",
            "TELEGRAM_GROUP_ID": "@test_group",
            "SOLANA_RPC": "https://api.mainnet-beta.solana.com",
            "WALLET_PRIVATE_KEY": [1, 2, 3, 4, 5],
            "TOKEN_MINT": "test_mint",
            "USE_DATABASE_STORAGE": False  # Force file storage
        }
        
        with open('test_config.json', 'w') as f:
            json.dump(test_config, f)
        
        # Initialize bot
        print("1️⃣ Initializing bot...")
        bot = RealMonitoringBot('test_config.json')
        print("✅ Bot initialized")
        
        # Add test transaction
        print("\n2️⃣ Adding test transaction...")
        success = bot.add_transaction_record(
            received_signature="bot_test_sig_123",
            sol_amount=3.0,
            wallet_address="bot_test_wallet_456",
            status="completed",
            sender_signature="bot_test_proof_789"
        )
        
        if success:
            print("✅ Transaction added successfully")
            print(f"📊 Transactions count: {len(bot._seen_transactions_detailed)}")
        else:
            print("❌ Failed to add transaction")
            return False
        
        # Save data
        print("\n3️⃣ Saving data...")
        bot._save_persistent_data()
        print("✅ Data saved")
        
        # Check if file exists and has content
        if os.path.exists('seen_transactions.json'):
            with open('seen_transactions.json', 'r') as f:
                saved_data = json.load(f)
            print(f"✅ File exists with {len(saved_data)} transactions")
        else:
            print("❌ File not found after save")
            return False
        
        # Test loading
        print("\n4️⃣ Testing reload...")
        bot._seen_transactions_detailed = {}
        bot._seen_transactions = set()
        bot._load_persistent_data()
        
        if len(bot._seen_transactions_detailed) > 0:
            print(f"✅ Data loaded successfully - {len(bot._seen_transactions_detailed)} transactions")
            return True
        else:
            print("❌ No data loaded")
            return False
            
    except Exception as e:
        print(f"❌ Bot integration test failed: {e}")
        return False
    finally:
        # Cleanup
        for file in ['test_config.json', 'seen_transactions.json']:
            if os.path.exists(file):
                os.remove(file)

if __name__ == "__main__":
    print("🚀 Starting Persistence Tests...")
    
    # Test 1: Basic file operations
    file_test = test_file_persistence()
    
    # Test 2: Bot integration
    bot_test = test_bot_integration()
    
    # Summary
    print("\n" + "="*50)
    print("📋 TEST SUMMARY:")
    print(f"File Persistence: {'✅ PASS' if file_test else '❌ FAIL'}")
    print(f"Bot Integration: {'✅ PASS' if bot_test else '❌ FAIL'}")
    
    if file_test and bot_test:
        print("\n🎉 All tests passed! Persistence is working correctly.")
        print("💡 Your bot will now properly save and load seen_transactions across deployments.")
    else:
        print("\n⚠️ Some tests failed. Check the issues above.")
        sys.exit(1)

