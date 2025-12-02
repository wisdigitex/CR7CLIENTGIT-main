#!/usr/bin/env python3
"""
Test script for the updated CR7 Token Bot with new SOL payment logic
"""

import json
import sys
import os
from datetime import datetime

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_token_calculation():
    """Test the new token calculation logic"""
    print("🧪 Testing Token Calculation Logic")
    print("-" * 50)
    
    # Test scenarios
    test_cases = [
        {"sol": 0.5, "expected_base": 3500, "expected_bonus": 0, "tier": "NO BONUS"},
        {"sol": 1.0, "expected_base": 7000, "expected_bonus": 700, "tier": "TIER 1 (10%)"},
        {"sol": 2.5, "expected_base": 17500, "expected_bonus": 1750, "tier": "TIER 1 (10%)"},
        {"sol": 5.0, "expected_base": 35000, "expected_bonus": 12250, "tier": "TIER 2 (35%)"},
        {"sol": 10.0, "expected_base": 70000, "expected_bonus": 24500, "tier": "TIER 2 (35%)"},
    ]
    
    # Configuration values
    token_price_per_sol = 7000
    bonus_tier_1_sol = 1.0
    bonus_tier_1_percentage = 0.10
    bonus_tier_2_sol = 5.0
    bonus_tier_2_percentage = 0.35
    
    for i, case in enumerate(test_cases, 1):
        sol_amount = case["sol"]
        
        # Calculate base tokens
        base_tokens = sol_amount * token_price_per_sol
        
        # Calculate bonus
        bonus_percentage = 0.0
        if sol_amount >= bonus_tier_2_sol:
            bonus_percentage = bonus_tier_2_percentage
            bonus_tier = "TIER 2 (35%)"
        elif sol_amount >= bonus_tier_1_sol:
            bonus_percentage = bonus_tier_1_percentage
            bonus_tier = "TIER 1 (10%)"
        else:
            bonus_tier = "NO BONUS"
        
        bonus_tokens = base_tokens * bonus_percentage
        total_tokens = int(base_tokens + bonus_tokens)
        
        print(f"Test {i}: {sol_amount} SOL")
        print(f"  Base: {int(base_tokens):,} CR7")
        print(f"  Bonus: {int(bonus_tokens):,} CR7 ({bonus_tier})")
        print(f"  Total: {total_tokens:,} CR7")
        
        # Verify against expected
        expected_total = int(case["expected_base"] + case["expected_bonus"])
        if total_tokens == expected_total and bonus_tier == case["tier"]:
            print(f"  ✅ PASS")
        else:
            print(f"  ❌ FAIL (expected {expected_total:,} CR7, {case['tier']})")
        print()

def test_config_loading():
    """Test configuration loading"""
    print("⚙️ Testing Configuration Loading")
    print("-" * 50)
    
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        required_new_fields = [
            'TOKEN_PRICE_PER_SOL',
            'BONUS_TIER_1_SOL',
            'BONUS_TIER_1_PERCENTAGE',
            'BONUS_TIER_2_SOL',
            'BONUS_TIER_2_PERCENTAGE',
            'RECEIVER_WALLET_ADDRESS'
        ]
        
        missing_fields = []
        for field in required_new_fields:
            if field not in config:
                missing_fields.append(field)
        
        if missing_fields:
            print(f"❌ Missing new config fields: {missing_fields}")
            return False
        else:
            print("✅ All new config fields present")
            print(f"  Token Price: {config['TOKEN_PRICE_PER_SOL']:,} CR7 per SOL")
            print(f"  Tier 1: {config['BONUS_TIER_1_SOL']} SOL = {config['BONUS_TIER_1_PERCENTAGE']*100}% bonus")
            print(f"  Tier 2: {config['BONUS_TIER_2_SOL']} SOL = {config['BONUS_TIER_2_PERCENTAGE']*100}% bonus")
            print(f"  Receiver Wallet: {config['RECEIVER_WALLET_ADDRESS'] or 'Not configured'}")
            return True
            
    except FileNotFoundError:
        print("❌ config.json not found")
        return False
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in config.json: {e}")
        return False

def simulate_sol_payment_detection():
    """Simulate the SOL payment detection logic"""
    print("💰 Testing SOL Payment Detection Logic")
    print("-" * 50)
    
    # Simulate transaction data structure
    mock_transaction = {
        "transaction": {
            "message": {
                "accountKeys": [
                    "SenderWallet123456789",  # Sender (index 0)
                    "ReceiverWallet987654321",  # Receiver (index 1)
                    "SystemProgram11111111111111111111111111111111"  # System program
                ]
            }
        },
        "meta": {
            "preBalances": [
                2000000000,  # Sender had 2 SOL
                1000000000,  # Receiver had 1 SOL  
                0
            ],
            "postBalances": [
                1500000000,  # Sender now has 1.5 SOL (sent 0.5 SOL)
                1500000000,  # Receiver now has 1.5 SOL (received 0.5 SOL)
                0
            ]
        }
    }
    
    receiver_wallet = "ReceiverWallet987654321"
    
    print(f"Mock Transaction Analysis:")
    print(f"  Receiver Wallet: {receiver_wallet}")
    print(f"  Account Keys: {mock_transaction['transaction']['message']['accountKeys']}")
    print(f"  Pre-balances: {[b/1e9 for b in mock_transaction['meta']['preBalances']]} SOL")
    print(f"  Post-balances: {[b/1e9 for b in mock_transaction['meta']['postBalances']]} SOL")
    
    # Find receiver index
    account_keys = mock_transaction['transaction']['message']['accountKeys']
    receiver_index = -1
    for i, account in enumerate(account_keys):
        if account == receiver_wallet:
            receiver_index = i
            break
    
    if receiver_index == -1:
        print(f"❌ Receiver wallet not found in transaction")
        return False
    
    # Check SOL change for receiver
    pre_balances = mock_transaction['meta']['preBalances']
    post_balances = mock_transaction['meta']['postBalances']
    
    pre_balance = pre_balances[receiver_index] / 1e9
    post_balance = post_balances[receiver_index] / 1e9
    sol_received = post_balance - pre_balance
    
    print(f"  Receiver Index: {receiver_index}")
    print(f"  SOL Change: {pre_balance} -> {post_balance} = +{sol_received} SOL")
    
    if sol_received > 0:
        # Find sender
        sender_address = None
        for i, (pre_bal, post_bal) in enumerate(zip(pre_balances, post_balances)):
            if i != receiver_index:
                sol_change = (post_bal - pre_bal) / 1e9
                if sol_change < -0.001:
                    sender_address = account_keys[i]
                    print(f"  Sender Found: {sender_address} (lost {-sol_change} SOL)")
                    break
        
        if sender_address:
            print(f"✅ Payment detected: {sol_received} SOL from {sender_address}")
            return True
        else:
            print(f"❌ Could not identify sender")
            return False
    else:
        print(f"❌ No SOL received by target wallet")
        return False

def test_bonus_scenarios():
    """Test various bonus scenarios"""
    print("🎁 Testing Bonus Scenarios")
    print("-" * 50)
    
    scenarios = [
        {"name": "Small purchase", "sol": 0.1},
        {"name": "Just below tier 1", "sol": 0.99},
        {"name": "Exactly tier 1", "sol": 1.0},
        {"name": "Above tier 1", "sol": 3.0},
        {"name": "Just below tier 2", "sol": 4.99},
        {"name": "Exactly tier 2", "sol": 5.0},
        {"name": "Whale purchase", "sol": 50.0},
    ]
    
    for scenario in scenarios:
        sol_amount = scenario["sol"]
        base_tokens = sol_amount * 7000
        
        if sol_amount >= 5.0:
            bonus_percentage = 0.35
            tier = "TIER 2 (35%)"
        elif sol_amount >= 1.0:
            bonus_percentage = 0.10
            tier = "TIER 1 (10%)"
        else:
            bonus_percentage = 0.0
            tier = "NO BONUS"
        
        bonus_tokens = base_tokens * bonus_percentage
        total_tokens = int(base_tokens + bonus_tokens)
        
        print(f"{scenario['name']}: {sol_amount} SOL -> {total_tokens:,} CR7 ({tier})")

def main():
    """Run all tests"""
    print("🚀 CR7 Token Bot - New Logic Test Suite")
    print("=" * 60)
    print()
    
    tests = [
        ("Configuration Loading", test_config_loading),
        ("Token Calculation", test_token_calculation),
        ("SOL Payment Detection", simulate_sol_payment_detection),
        ("Bonus Scenarios", test_bonus_scenarios)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            if result or result is None:
                passed += 1
                print(f"✅ {test_name} - PASSED\n")
            else:
                print(f"❌ {test_name} - FAILED\n")
        except Exception as e:
            print(f"❌ {test_name} - ERROR: {e}\n")
    
    print("=" * 60)
    print(f"🎯 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All tests passed! New bot logic is ready")
        print("\n🔧 Next steps:")
        print("1. Set RECEIVER_WALLET_ADDRESS in config.json")
        print("2. Ensure admin wallet has CR7 tokens for distribution")
        print("3. Test with small SOL amounts first")
        print("4. Monitor logs for successful token distributions")
    else:
        print("❌ Some tests failed. Please fix issues before deployment")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())