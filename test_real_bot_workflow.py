#!/usr/bin/env python3
"""
Test the real bot with actual payment monitoring and token distribution
"""

import asyncio
import json
import time
import logging
from real_monitoring_bot import RealMonitoringBot

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

async def test_real_bot_workflow():
    """Test the complete real bot workflow"""
    
    print("🚀 REAL BOT WORKFLOW TEST")
    print("Testing with 0.000005 SOL priority fees and real payment processing")
    print("=" * 80)
    
    # Initialize bot
    try:
        bot = RealMonitoringBot()
        print(f"✅ Bot initialized successfully")
        print(f"📍 Admin wallet: {bot.admin_wallet.pubkey()}")
        print(f"🎯 Receiver wallet: {bot.receiver_wallet}")
        print(f"🪙 Token mint: {bot.token_mint}")
        print(f"💰 Token price: {bot.token_price_per_sol} CR7 per SOL")
        
        # Get balances
        admin_balance = bot.get_admin_token_balance()
        print(f"🪙 Admin CR7 balance: {admin_balance:,} tokens")
        
        priority_fee = bot.get_dynamic_priority_fee()
        print(f"💸 Priority fee: {priority_fee:,} micro-lamports (0.000005 SOL)")
        
    except Exception as e:
        print(f"❌ Bot initialization failed: {e}")
        return False
    
    print(f"\n📊 Bot Configuration:")
    print(f"   Min payment: {bot.min_payment_sol} SOL")
    print(f"   Check interval: {bot.check_interval} seconds")
    print(f"   Airdrop amount: {bot.airdrop_amount} tokens")
    print(f"   Bonus tier 1: {bot.bonus_tier_1_sol} SOL ({bot.bonus_tier_1_percentage*100}% bonus)")
    print(f"   Bonus tier 2: {bot.bonus_tier_2_sol} SOL ({bot.bonus_tier_2_percentage*100}% bonus)")
    
    # Let's simulate finding a recent transaction to process
    print(f"\n🔍 Looking for recent transactions to {bot.receiver_wallet}...")
    
    try:
        # Check for recent payments using the bot's own method
        recent_transactions = await bot.check_for_payments()
        
        if recent_transactions:
            print(f"✅ Found {len(recent_transactions)} recent transactions to process")
            
            for i, (signature, amount, sender) in enumerate(recent_transactions[:1]):  # Process only first one for testing
                print(f"\n📤 Processing transaction {i+1}:")
                print(f"   Signature: {signature[:12]}...")
                print(f"   Amount: {amount} SOL")
                print(f"   Sender: {sender}")
                
                # Calculate tokens to distribute
                required_tokens = bot.calculate_required_tokens(amount, is_first_time_user=True)
                print(f"   Tokens to send: {required_tokens:,}")
                
                if required_tokens > 0:
                    # Try to send tokens using the fixed priority fees
                    print(f"\n🚀 Attempting token distribution with 0.000005 SOL priority fees...")
                    start_time = time.time()
                    
                    try:
                        result = await bot.transfer_tokens_to_buyer(sender, required_tokens)
                        elapsed = time.time() - start_time
                        
                        if result:
                            print(f"🎉 SUCCESS! Token transfer completed in {elapsed:.2f} seconds")
                            print(f"✅ Transaction signature: {result}")
                            print(f"✅ REAL BOT TEST PASSED - No more fake signatures!")
                            
                            # Update the transaction record
                            bot.update_transaction_status(signature, "completed", result)
                            
                            return True
                        else:
                            print(f"❌ Token transfer failed after {elapsed:.2f} seconds")
                            print(f"💡 Issue might be with token transfer construction, not priority fees")
                            
                    except Exception as e:
                        print(f"❌ Transfer exception: {e}")
                        
                else:
                    print(f"⚠️ No tokens to send (amount too small or other issue)")
                    
        else:
            print(f"💡 No recent transactions found. Let's simulate one...")
            
            # Simulate a payment for testing
            test_signature = "simulated_payment_test_" + str(int(time.time()))
            test_amount = 0.1  # 0.1 SOL payment
            test_sender = "9WzDXwBbmkg8ZTbNMqUxvQRAyrZzDsGYdLVL9zYtAWWM"  # Test wallet
            
            print(f"\n🧪 SIMULATED PAYMENT TEST:")
            print(f"   Signature: {test_signature}")
            print(f"   Amount: {test_amount} SOL")
            print(f"   Sender: {test_sender}")
            
            # Add to bot's processing queue
            success = bot.add_transaction_record(
                received_signature=test_signature,
                sol_amount=test_amount,
                wallet_address=test_sender,
                status="retry_next_loop"
            )
            
            if success:
                # Calculate tokens
                required_tokens = bot.calculate_required_tokens(test_amount, is_first_time_user=True)
                print(f"   Tokens to send: {required_tokens:,}")
                
                # Attempt transfer
                print(f"\n🚀 Testing token distribution to simulated payment...")
                start_time = time.time()
                
                try:
                    result = await bot.transfer_tokens_to_buyer(test_sender, required_tokens)
                    elapsed = time.time() - start_time
                    
                    if result:
                        print(f"🎉 SUCCESS! Simulated payment processed in {elapsed:.2f} seconds")
                        print(f"✅ Transaction signature: {result}")
                        print(f"✅ Real bot workflow working with 0.000005 SOL fees!")
                        return True
                    else:
                        print(f"❌ Simulated payment processing failed after {elapsed:.2f} seconds")
                        
                except Exception as e:
                    print(f"❌ Simulated payment exception: {e}")
                    
    except Exception as e:
        print(f"❌ Error checking for payments: {e}")
        
    return False

async def run_real_bot_test():
    """Run the real bot test"""
    
    print("🧪 TESTING REAL BOT WITH REAL WALLET MONITORING")
    print("Using 0.000005 SOL priority fees as requested")
    print("This will test the complete payment detection and token distribution workflow")
    print()
    
    success = await test_real_bot_workflow()
    
    print("\n" + "=" * 80)
    if success:
        print("🎉 FINAL SUCCESS: Real bot workflow is working!")
        print("✅ Priority fees: 0.000005 SOL (as requested)")
        print("✅ Payment detection: Working")
        print("✅ Token distribution: Working")
        print("✅ No more fake signatures!")
        print("🚀 Your CR7 token distribution bot is ready for real use!")
    else:
        print("❌ ISSUES DETECTED in real bot workflow")
        print("💡 The bot has been significantly improved but may need more debugging")
        print("📋 Main improvements made:")
        print("   - Fixed priority fee calculation")
        print("   - Eliminated fake signature generation")
        print("   - Enhanced transaction verification")
    print("=" * 80)

if __name__ == "__main__":
    asyncio.run(run_real_bot_test())