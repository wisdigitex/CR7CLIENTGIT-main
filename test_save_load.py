#!/usr/bin/env python3
"""
Simple test to verify the save/load mechanism works correctly
"""

import json
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from real_monitoring_bot import RealMonitoringBot

def test_save_load():
    """Test the save/load mechanism directly"""
    
    # Create a minimal config
    test_config = {
        "TELEGRAM_BOT_TOKEN": "test_token",
        "TELEGRAM_GROUP_ID": "-1001234567890", 
        "TOKEN_MINT": "test_mint_address",
        "TOKEN_SYMBOL": "CR7",
        "SOLANA_RPC": "https://api.mainnet-beta.solana.com",
        "RECEIVER_WALLET_ADDRESS": "test_receiver_wallet",
        "WALLET_PRIVATE_KEY": [1] * 32,
        "MIN_PAYMENT_SOL": 0.001
    }
    
    with open('test_config.json', 'w') as f:
        json.dump(test_config, f)
    
    try:
        # Initialize bot
        bot = RealMonitoringBot('test_config.json')
        
        print("🧪 Testing Save/Load Mechanism")
        print("=" * 50)
        
        # Clear existing data
        bot._seen_transactions_detailed = {}
        bot._seen_transactions = set()
        
        # Add a test transaction
        print("\n1️⃣ Adding test transaction...")
        success = bot.add_transaction_record(
            received_signature="save_test_signature_123",
            sol_amount=1.5,
            wallet_address="save_test_wallet_456",
            status="completed",
            sender_signature="save_test_proof_789"
        )
        
        if success:
            print("✅ Transaction added successfully")
            print(f"📊 Detailed transactions count: {len(bot._seen_transactions_detailed)}")
            print(f"📊 Legacy transactions count: {len(bot._seen_transactions)}")
        else:
            print("❌ Failed to add transaction")
            return
        
        # Show what we're about to save
        print(f"\n2️⃣ Data to be saved:")
        print(f"Type: {type(bot._seen_transactions_detailed)}")
        print(f"Content: {json.dumps(bot._seen_transactions_detailed, indent=2)}")
        
        # Save data
        print(f"\n3️⃣ Saving data...")
        bot._save_persistent_data()
        
        # Check what was actually saved
        print(f"\n4️⃣ Checking saved file...")
        try:
            with open('seen_transactions.json', 'r') as f:
                saved_data = json.load(f)
                print(f"File type: {type(saved_data)}")
                print(f"File content: {json.dumps(saved_data, indent=2)}")
        except Exception as e:
            print(f"❌ Error reading file: {e}")
        
        # Test loading back
        print(f"\n5️⃣ Testing reload...")
        bot._seen_transactions_detailed = {}
        bot._seen_transactions = set()
        bot._load_persistent_data()
        
        print(f"📊 After reload - Detailed: {len(bot._seen_transactions_detailed)}")
        print(f"📊 After reload - Legacy: {len(bot._seen_transactions)}")
        
        if "save_test_signature_123" in bot._seen_transactions_detailed:
            tx_data = bot._seen_transactions_detailed["save_test_signature_123"]
            print(f"✅ Transaction found with details: {json.dumps(tx_data, indent=2)}")
        else:
            print(f"❌ Transaction not found in detailed data")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        if os.path.exists('test_config.json'):
            os.remove('test_config.json')

if __name__ == "__main__":
    test_save_load()