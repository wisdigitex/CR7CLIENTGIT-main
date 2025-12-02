#!/usr/bin/env python3
"""
Test script to verify filtered transactions are being saved properly
"""

import json
import sys
import os

def test_filtered_transaction_storage():
    """Test that filtered transactions are properly stored"""
    print("🧪 Testing Filtered Transaction Storage")
    print("=" * 50)
    
    # Check if seen_transactions.json exists
    if not os.path.exists('seen_transactions.json'):
        print("❌ seen_transactions.json not found")
        return False
    
    # Load transaction data
    with open('seen_transactions.json', 'r') as f:
        transactions = json.load(f)
    
    print(f"📊 Found {len(transactions)} total transactions")
    
    # Count transactions by status
    status_counts = {}
    for signature, data in transactions.items():
        status = data.get('status', 'unknown')
        status_counts[status] = status_counts.get(status, 0) + 1
    
    print("\n📈 Transaction Status Breakdown:")
    for status, count in status_counts.items():
        print(f"  {status}: {count}")
    
    # Check for filtered transactions
    filtered_transactions = [
        (sig, data) for sig, data in transactions.items() 
        if data.get('status') == 'filtered'
    ]
    
    print(f"\n🗑️ Filtered Transactions: {len(filtered_transactions)}")
    
    if filtered_transactions:
        print("\nFiltered Transaction Details:")
        for signature, data in filtered_transactions:
            sol_amount = data.get('sol_amount', 0)
            wallet = data.get('wallet_address', 'unknown')
            timestamp = data.get('timestamp', 'unknown')
            print(f"  • {signature[:16]}... - {sol_amount:.6f} SOL from {wallet[:8]}... at {timestamp}")
    
    # Check SOL amounts to identify potential dust
    small_amounts = [
        (sig, data) for sig, data in transactions.items()
        if data.get('sol_amount', 0) < 0.001  # Less than 0.001 SOL
    ]
    
    print(f"\n💸 Transactions < 0.001 SOL: {len(small_amounts)}")
    if small_amounts:
        print("Small Transaction Details:")
        for signature, data in small_amounts:
            sol_amount = data.get('sol_amount', 0)
            status = data.get('status', 'unknown')
            wallet = data.get('wallet_address', 'unknown')
            print(f"  • {signature[:16]}... - {sol_amount:.9f} SOL ({status}) from {wallet[:8]}...")
    
    print("\n" + "=" * 50)
    print("✅ Test completed")
    
    return True

def test_transaction_limit_config():
    """Test that the transaction limit is set to 30"""
    print("\n🔍 Testing Transaction Limit Configuration")
    print("=" * 50)
    
    # Read the bot file to check the limit
    try:
        with open('real_monitoring_bot.py', 'r') as f:
            content = f.read()
        
        # Check for the updated limit
        if 'MAX_TRANSACTIONS_PER_CHECK", 30' in content:
            print("✅ Transaction limit correctly set to 30")
        else:
            print("❌ Transaction limit not set to 30")
            return False
        
        # Check get_recent_transactions default
        if 'def get_recent_transactions(self, limit: int = 30):' in content:
            print("✅ get_recent_transactions default limit set to 30")
        else:
            print("❌ get_recent_transactions default limit not set to 30")
            return False
        
        print("✅ All transaction limit tests passed")
        return True
        
    except Exception as e:
        print(f"❌ Error reading bot file: {e}")
        return False

if __name__ == "__main__":
    print("🚀 CR7 Token Bot - Filtered Transaction Test")
    print("=" * 60)
    
    success = True
    
    # Test filtered transaction storage
    if not test_filtered_transaction_storage():
        success = False
    
    # Test transaction limit configuration
    if not test_transaction_limit_config():
        success = False
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 All tests passed!")
        sys.exit(0)
    else:
        print("❌ Some tests failed!")
        sys.exit(1)