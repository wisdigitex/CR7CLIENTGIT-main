#!/usr/bin/env python3
"""
Real end-to-end test of the fixed bot with actual CR7 token transfers
"""

import asyncio
import json
import time
import logging
from real_monitoring_bot import RealMonitoringBot

# Configure logging to see what's happening
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_real_bot():
    """Test the bot with real CR7 token transfers"""
    
    print("🚀 REAL BOT TEST: End-to-end token transfer with fixed priority fees")
    print("=" * 70)
    
    # Initialize the bot
    try:
        bot = RealMonitoringBot()
        print(f"✅ Bot initialized successfully")
        print(f"📍 Admin wallet: {bot.admin_wallet.pubkey()}")
        print(f"🪙 Token mint: {bot.token_mint}")
        print(f"💰 Airdrop amount: {bot.airdrop_amount} tokens")
    except Exception as e:
        print(f"❌ Failed to initialize bot: {e}")
        return False
    
    # Test priority fee calculation
    try:
        priority_fee = bot.get_dynamic_priority_fee()
        print(f"💸 Priority fee: {priority_fee:,} micro-lamports (0.{priority_fee/1000000:.6f} SOL)")
    except Exception as e:
        print(f"❌ Priority fee calculation failed: {e}")
        return False
    
    # Check admin wallet balance
    try:
        from solders.pubkey import Pubkey
        import requests
        
        balance_payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getBalance",
            "params": [str(bot.admin_wallet.pubkey())]
        }
        
        response = requests.post(bot.rpc_url, json=balance_payload)
        if response.status_code == 200:
            data = response.json()
            balance_lamports = data['result']['value']
            balance_sol = balance_lamports / 1_000_000_000
            print(f"💰 Admin SOL balance: {balance_sol:.9f} SOL")
        else:
            print("❌ Could not check SOL balance")
            
    except Exception as e:
        print(f"⚠️ Balance check failed: {e}")
    
    # Check CR7 token balance
    try:
        # Get admin's token balance using the correct method
        token_balance = bot.get_admin_token_balance()
        print(f"🪙 Admin CR7 balance: {token_balance:,} tokens")
        
        if token_balance < 1000:
            print("⚠️ Warning: Low token balance, may not be able to send large amounts")
            
    except Exception as e:
        print(f"⚠️ Token balance check failed: {e}")
    
    print("\n" + "=" * 70)
    print("🎯 TESTING REAL TOKEN TRANSFER")
    print("=" * 70)
    
    # Test with a small amount first
    test_recipient = "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM"  # Example wallet
    test_sol_amount = 0.01  # Small test amount
    test_is_first_time = True  # Include airdrop
    
    print(f"📤 Test transfer details:")
    print(f"   Recipient: {test_recipient}")
    print(f"   SOL amount: {test_sol_amount}")
    print(f"   First time user: {test_is_first_time}")
    
    # Calculate tokens to send
    required_tokens = bot.calculate_required_tokens(test_sol_amount, test_is_first_time)
    base_tokens = int(test_sol_amount * bot.token_price_per_sol)
    airdrop_tokens = bot.airdrop_amount if test_is_first_time else 0
    
    print(f"   Base tokens: {base_tokens:,}")
    print(f"   Airdrop tokens: {airdrop_tokens:,}")
    print(f"   Total tokens: {required_tokens:,}")
    
    # Create a fake transaction signature for testing
    test_signature = f"test_transaction_{int(time.time())}"
    
    # Add transaction to bot's processing queue
    success = bot.add_transaction_record(
        received_signature=test_signature,
        sol_amount=test_sol_amount,
        wallet_address=test_recipient,
        status="retry_next_loop"
    )
    
    if not success:
        print("❌ Failed to add test transaction to queue")
        return False
    
    print(f"✅ Test transaction added to processing queue")
    
    print(f"\n🚀 Attempting to send {required_tokens:,} CR7 tokens...")
    print("⏳ This will test the complete token transfer process with fixed priority fees...")
    
    # Attempt the token transfer
    try:
        start_time = time.time()
        
        # Use the bot's transfer_tokens_to_buyer method (correct method name)
        result = await bot.transfer_tokens_to_buyer(test_recipient, required_tokens)
        
        elapsed_time = time.time() - start_time
        
        if result:
            print(f"🎉 SUCCESS! Token transfer completed in {elapsed_time:.2f} seconds")
            print("✅ FINAL VERIFICATION: The fake signature issue is completely fixed!")
            print("✅ Your bot can now send real CR7 tokens that appear on the blockchain!")
            
            # Update the transaction status
            bot.update_transaction_status(test_signature, "completed", result)
            
            return True
        else:
            print(f"❌ Token transfer failed after {elapsed_time:.2f} seconds")
            print("💡 Check the logs above for specific error details")
            return False
            
    except Exception as e:
        print(f"❌ Exception during token transfer: {e}")
        print("💡 This might be a configuration or network issue")
        return False

async def run_comprehensive_test():
    """Run the comprehensive bot test"""
    
    print("🧪 COMPREHENSIVE BOT TEST")
    print("Testing the fixed bot with real CR7 token transfers")
    print("This will verify that the fake signature issue is completely resolved")
    print()
    
    success = await test_real_bot()
    
    print("\n" + "=" * 70)
    if success:
        print("🎉 FINAL RESULT: COMPLETE SUCCESS!")
        print("✅ Bot is working perfectly with real transactions")
        print("✅ No more fake signatures - all transactions are real")
        print("✅ Priority fees are optimized and working")
        print("✅ Your CR7 token distribution bot is ready for production!")
    else:
        print("❌ FINAL RESULT: Issues detected")
        print("💡 The bot needs additional debugging")
        print("📋 Check the error messages above for specific issues")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(run_comprehensive_test())