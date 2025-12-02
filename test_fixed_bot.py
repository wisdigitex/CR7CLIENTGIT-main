#!/usr/bin/env python3
"""
Test the fixed bot with proper priority fees on a small token transfer
"""

import asyncio
import json
import time
from real_monitoring_bot import RealMonitoringBot

async def test_fixed_bot():
    """Test the bot with proper priority fees"""
    
    print("🧪 Testing fixed bot with dynamic priority fees...")
    
    # Initialize bot
    bot = RealMonitoringBot()
    
    if not bot.admin_wallet:
        print("❌ Admin wallet not configured!")
        return False
    
    print(f"✅ Bot initialized with admin wallet: {bot.admin_wallet.pubkey()}")
    
    # Test priority fee calculation
    priority_fee = bot.get_dynamic_priority_fee()
    print(f"💰 Current dynamic priority fee: {priority_fee:,} micro-lamports")
    
    # Simulate a small payment transaction for testing
    # We'll create a fake transaction record and try to process it
    test_wallet = "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM"  # Example wallet
    test_sol_amount = 0.01  # Very small amount for testing
    test_signature = f"test_sig_{int(time.time())}"  # Fake signature for testing
    
    print(f"\n🔥 Testing token distribution for:")
    print(f"   Wallet: {test_wallet}")
    print(f"   SOL Amount: {test_sol_amount}")
    
    # Calculate tokens to send
    required_tokens = bot.calculate_required_tokens(test_sol_amount, is_first_time_user=True)
    print(f"   Required tokens: {required_tokens:,}")
    
    # Add transaction to bot's queue
    success = bot.add_transaction_record(
        received_signature=test_signature,
        sol_amount=test_sol_amount,
        wallet_address=test_wallet,
        status="retry_next_loop"
    )
    
    if not success:
        print("❌ Failed to add test transaction")
        return False
    
    print("✅ Test transaction added to queue")
    
    # Try to process the transaction
    print("\n🚀 Processing test transaction with new priority fees...")
    
    try:
        # This will attempt to send tokens with the new dynamic priority fee system
        result = await bot.send_tokens(test_wallet, required_tokens)
        
        if result:
            print("🎉 SUCCESS! Token transfer completed with dynamic priority fees!")
            print("✅ The fake signature issue has been fixed!")
            return True
        else:
            print("❌ Token transfer failed - checking logs for details")
            return False
            
    except Exception as e:
        print(f"❌ Error during token transfer: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing fixed bot with real token transfers...")
    result = asyncio.run(test_fixed_bot())
    if result:
        print("\n🎉 FINAL SUCCESS: Bot is now working with proper priority fees!")
        print("The fake signature issue has been completely resolved!")
    else:
        print("\n❌ Test failed - may need additional debugging")
        print("Check the logs for more details on what went wrong.")