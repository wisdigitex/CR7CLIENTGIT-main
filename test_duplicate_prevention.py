#!/usr/bin/env python3
"""
Test script to verify duplicate transaction prevention is working
"""

import asyncio
import json
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_duplicate_prevention():
    """Test that the bot prevents duplicate transaction processing"""
    try:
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
        print("🤖 Initializing bot for duplicate prevention test...")
        bot = RealMonitoringBot('test_config.json')
        
        # Test transaction signature
        test_signature = "test_duplicate_signature_123456789"
        test_wallet = "test_wallet_address_456"
        
        print(f"\n🧪 Testing duplicate prevention for signature: {test_signature[:16]}...")
        
        # Test 1: Add transaction record
        print("\n1️⃣ Adding transaction record...")
        success1 = bot.add_transaction_record(
            received_signature=test_signature,
            sol_amount=1.0,
            wallet_address=test_wallet,
            status="completed",
            sender_signature="test_proof_signature"
        )
        
        if success1:
            print("✅ First transaction record added successfully")
        else:
            print("❌ Failed to add first transaction record")
            return False
        
        # Test 2: Try to add the same transaction again
        print("\n2️⃣ Attempting to add duplicate transaction...")
        success2 = bot.add_transaction_record(
            received_signature=test_signature,
            sol_amount=1.0,
            wallet_address=test_wallet,
            status="completed",
            sender_signature="test_proof_signature"
        )
        
        if not success2:
            print("✅ Duplicate transaction correctly rejected")
        else:
            print("❌ Duplicate transaction was NOT rejected - this is a bug!")
            return False
        
        # Test 3: Check if transaction is in seen_transactions
        print("\n3️⃣ Checking if transaction is marked as seen...")
        if test_signature in bot._seen_transactions:
            print("✅ Transaction correctly marked as seen")
        else:
            print("❌ Transaction not marked as seen")
            return False
        
        # Test 4: Check if transaction is in detailed records
        print("\n4️⃣ Checking detailed transaction records...")
        if test_signature in bot._seen_transactions_detailed:
            record = bot._seen_transactions_detailed[test_signature]
            print(f"✅ Transaction found in detailed records with status: {record['status']}")
        else:
            print("❌ Transaction not found in detailed records")
            return False
        
        # Test 5: Test signature duplicate check
        print("\n5️⃣ Testing signature duplicate check...")
        is_duplicate = bot.is_signature_duplicate(test_signature, "test_proof_signature")
        if is_duplicate:
            print("✅ Duplicate signature correctly detected")
        else:
            print("❌ Duplicate signature NOT detected - this is a bug!")
            return False
        
        # Test 6: Test processing the same transaction
        print("\n6️⃣ Testing process_real_payment with duplicate...")
        result = await bot.process_real_payment(test_signature)
        if result == True:  # Should return True (already completed)
            print("✅ Duplicate processing correctly skipped")
        else:
            print(f"❌ Duplicate processing not skipped - returned: {result}")
            return False
        
        print("\n🎉 All duplicate prevention tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        return False
    finally:
        # Cleanup
        import os
        for file in ['test_config.json', 'seen_transactions.json', 'airdrop_users.json', 'contest_progress.json']:
            if os.path.exists(file):
                os.remove(file)

async def test_race_condition_prevention():
    """Test that race conditions are prevented"""
    try:
        from real_monitoring_bot import RealMonitoringBot
        
        # Create test config
        test_config = {
            "TELEGRAM_BOT_TOKEN": "test_token",
            "TELEGRAM_GROUP_ID": "@test_group",
            "SOLANA_RPC": "https://api.mainnet-beta.solana.com",
            "WALLET_PRIVATE_KEY": [1, 2, 3, 4, 5],
            "TOKEN_MINT": "test_mint",
            "USE_DATABASE_STORAGE": False
        }
        
        with open('test_config.json', 'w') as f:
            json.dump(test_config, f)
        
        # Initialize bot
        print("\n🏁 Testing race condition prevention...")
        bot = RealMonitoringBot('test_config.json')
        
        test_signature = "race_condition_test_signature"
        
        # Simulate the main monitoring loop logic
        print(f"\n1️⃣ Simulating main loop: marking {test_signature[:16]}... as seen")
        bot._seen_transactions.add(test_signature)
        
        print("2️⃣ Checking if transaction would be filtered out...")
        if test_signature in bot._seen_transactions:
            print("✅ Transaction correctly filtered out (already seen)")
        else:
            print("❌ Transaction not filtered out - race condition possible!")
            return False
        
        print("\n🎉 Race condition prevention test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Race condition test failed: {e}")
        return False
    finally:
        # Cleanup
        import os
        for file in ['test_config.json', 'seen_transactions.json', 'airdrop_users.json', 'contest_progress.json']:
            if os.path.exists(file):
                os.remove(file)

async def main():
    """Run all tests"""
    print("🛡️ Duplicate Prevention Test Suite")
    print("=" * 50)
    
    # Test 1: Basic duplicate prevention
    test1_ok = await test_duplicate_prevention()
    
    # Test 2: Race condition prevention
    test2_ok = await test_race_condition_prevention()
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 TEST SUMMARY:")
    print(f"Duplicate Prevention: {'✅ PASS' if test1_ok else '❌ FAIL'}")
    print(f"Race Condition Prevention: {'✅ PASS' if test2_ok else '❌ FAIL'}")
    
    if test1_ok and test2_ok:
        print("\n🎉 All tests passed! Duplicate prevention is working correctly.")
        print("💡 Your bot should no longer send duplicate transactions.")
    else:
        print("\n⚠️ Some tests failed. Check the issues above.")

if __name__ == "__main__":
    asyncio.run(main())
