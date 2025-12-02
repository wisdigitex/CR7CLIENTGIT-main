#!/usr/bin/env python3
"""
Quick script to view the detailed transaction data and demonstrate the new format
"""

import asyncio
import json
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from real_monitoring_bot import RealMonitoringBot

async def show_transaction_details():
    """Display detailed transaction information"""
    try:
        # Create a minimal config for testing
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
        
        # Initialize bot
        bot = RealMonitoringBot('test_config.json')
        
        print("🔍 Current Transaction Data Structure:")
        print("=" * 60)
        
        print(f"\n📊 Total transactions in memory: {len(bot._seen_transactions_detailed)}")
        print(f"📊 Legacy transaction count: {len(bot._seen_transactions)}")
        
        print("\n📋 Detailed Transaction Records:")
        for signature, details in bot._seen_transactions_detailed.items():
            print(f"\n🔹 Signature: {signature[:20]}...")
            print(f"   💰 SOL Amount: {details.get('sol_amount', 'N/A')}")
            print(f"   👛 Wallet: {details.get('wallet_address', 'N/A')[:20]}...")
            print(f"   📈 Status: {details.get('status', 'N/A')}")
            print(f"   ✅ Proof: {(details.get('sender_signature') or 'None')[:20]}...")
            print(f"   📅 Created: {details.get('timestamp', 'N/A')}")
            print(f"   🔄 Updated: {details.get('last_updated', 'N/A')}")
        
        # Show transactions by status
        print("\n📈 Transactions by Status:")
        for status in ["completed", "retry_next_loop", "filtered"]:
            count = len(bot.get_transactions_by_status(status))
            print(f"   {status}: {count}")
        
        # Test adding a new transaction to see the structure in action
        print(f"\n🧪 Testing new transaction addition...")
        success = bot.add_transaction_record(
            received_signature="demo_signature_12345",
            sol_amount=2.5,
            wallet_address="demo_wallet_address_67890",
            status="completed",
            sender_signature="demo_proof_signature_abcde"
        )
        
        if success:
            print("✅ Successfully added demo transaction")
            
            # Show the newly added transaction
            demo_tx = bot._seen_transactions_detailed.get("demo_signature_12345")
            if demo_tx:
                print("\n🆕 Newly Added Transaction:")
                print(json.dumps(demo_tx, indent=2))
        else:
            print("❌ Failed to add demo transaction")
        
        # Save and show file format
        bot._save_persistent_data()
        
        print(f"\n💾 Data saved to file. File format check:")
        try:
            with open('seen_transactions.json', 'r') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    print("✅ File is in new detailed format (dict)")
                    print(f"📊 File contains {len(data)} detailed transaction records")
                else:
                    print("⚠️ File is in legacy format (list)")
                    print(f"📊 File contains {len(data)} signature strings")
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            
        # Cleanup
        if os.path.exists('test_config.json'):
            os.remove('test_config.json')
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(show_transaction_details())