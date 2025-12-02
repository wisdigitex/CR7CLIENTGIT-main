#!/usr/bin/env python3
"""
Test token transfer to admin wallet itself (self-transfer)
"""

import asyncio
import json
import time
import logging
from real_monitoring_bot import RealMonitoringBot

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_self_transfer():
    """Test sending tokens to admin wallet itself"""
    
    print("🧪 SELF-TRANSFER TEST: Sending tokens to admin wallet itself")
    print("=" * 70)
    
    # Initialize bot
    try:
        bot = RealMonitoringBot()
        print(f"✅ Bot initialized")
        print(f"📍 Admin wallet: {bot.admin_wallet.pubkey()}")
        
        # Get current token balance
        initial_balance = bot.get_admin_token_balance()
        print(f"🪙 Initial CR7 balance: {initial_balance:,} tokens")
        
        # Get priority fee
        priority_fee = bot.get_dynamic_priority_fee()
        print(f"💸 Priority fee: {priority_fee:,} micro-lamports")
        
    except Exception as e:
        print(f"❌ Bot initialization failed: {e}")
        return False
    
    # Test parameters - send to admin wallet itself
    admin_address = str(bot.admin_wallet.pubkey())
    test_tokens = 1  # Send 1 token to self
    
    print(f"\n🔄 Testing self-transfer:")
    print(f"   From: {admin_address}")
    print(f"   To: {admin_address}")
    print(f"   Tokens: {test_tokens:,}")
    
    try:
        print("\n🚀 Starting token transfer...")
        start_time = time.time()
        
        # Use the transfer method
        result = await bot.transfer_tokens_to_buyer(admin_address, test_tokens)
        
        elapsed_time = time.time() - start_time
        
        if result:
            print(f"🎉 SUCCESS! Self-transfer completed in {elapsed_time:.2f} seconds")
            print(f"✅ Transaction signature: {result}")
            
            # Verify the transaction exists on blockchain
            print("\n🔍 Verifying transaction on blockchain...")
            
            # Wait a moment for confirmation
            await asyncio.sleep(5)
            
            # Check if transaction exists
            import requests
            verify_payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getTransaction",
                "params": [
                    result,
                    {
                        "encoding": "json",
                        "commitment": "confirmed",
                        "maxSupportedTransactionVersion": 0
                    }
                ]
            }
            
            response = requests.post(bot.rpc_url, json=verify_payload)
            if response.status_code == 200:
                data = response.json()
                if data.get("result"):
                    print("🎉 TRANSACTION VERIFIED ON BLOCKCHAIN!")
                    tx_data = data["result"]
                    print(f"📊 Slot: {tx_data.get('slot')}")
                    print(f"📊 Block time: {tx_data.get('blockTime')}")
                    
                    meta = tx_data.get("meta", {})
                    if meta.get("err"):
                        print(f"❌ Transaction error: {meta['err']}")
                    else:
                        print(f"✅ Transaction successful!")
                        print(f"💰 Fee paid: {meta.get('fee', 'unknown')} lamports")
                        
                        # Check final balance
                        final_balance = bot.get_admin_token_balance()
                        print(f"🪙 Final balance: {final_balance:,} tokens")
                        print(f"📈 Balance change: {final_balance - initial_balance:+,} tokens")
                        
                        return True
                else:
                    print("❌ Transaction not found on blockchain (but signature matched)")
            else:
                print(f"❌ Could not verify transaction: HTTP {response.status_code}")
                
        else:
            print(f"❌ Transfer failed after {elapsed_time:.2f} seconds")
            
    except Exception as e:
        print(f"❌ Transfer exception: {e}")
        
    return False

if __name__ == "__main__":
    print("🧪 Testing self-transfer to validate fixed priority fees...")
    print("This avoids account ownership issues by using admin wallet as both sender and receiver")
    print()
    
    result = asyncio.run(test_self_transfer())
    if result:
        print("\n🎉 FINAL SUCCESS: Priority fee fix is working perfectly!")
        print("✅ Bot can send real transactions with proper fees")
        print("✅ Fake signature issue is completely resolved!")
    else:
        print("\n❌ Test failed - needs further investigation")
        print("Check logs for specific error details")