#!/usr/bin/env python3
"""
Test script to verify that the bot properly uses MIN_PAYMENT_SOL from config
instead of hardcoded dust filter values.
"""

import json
import sys
import os

def test_config_minimum_usage():
    """Test that bot uses config minimum payment setting"""
    
    # Load the config file
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print("❌ config.json not found!")
        return False
    
    min_payment = config.get('MIN_PAYMENT_SOL', 0)
    print(f"🔍 Config MIN_PAYMENT_SOL: {min_payment} SOL")
    
    # Check if we have the real_monitoring_bot.py file
    if not os.path.exists('real_monitoring_bot.py'):
        print("❌ real_monitoring_bot.py not found!")
        return False
    
    # Read the bot file and check for proper config usage
    with open('real_monitoring_bot.py', 'r', encoding='utf-8') as f:
        bot_content = f.read()
    
    # Check that the bot loads MIN_PAYMENT_SOL from config
    if 'self.min_payment_sol = self.config.get("MIN_PAYMENT_SOL"' in bot_content:
        print("✅ Bot properly loads MIN_PAYMENT_SOL from config")
    else:
        print("❌ Bot doesn't load MIN_PAYMENT_SOL from config")
        return False
    
    # Check that sender detection uses min_payment_sol instead of hardcoded 0.001
    if 'sol_change < -self.min_payment_sol' in bot_content:
        print("✅ Sender detection uses config minimum instead of hardcoded value")
    else:
        print("❌ Sender detection still uses hardcoded value")
        return False
    
    # Check that dust filtering uses self.min_payment_sol
    if 'analysis["sol_received"] < self.min_payment_sol' in bot_content:
        print("✅ Dust filtering uses config minimum payment setting")
    else:
        print("❌ Dust filtering doesn't use config setting")
        return False
    
    print(f"\n🎉 SUCCESS: Bot now uses config setting ({min_payment} SOL) instead of hardcoded values!")
    print(f"💡 Any transaction below {min_payment} SOL will be filtered as dust")
    print("📝 To change minimum payment, update MIN_PAYMENT_SOL in config.json")
    
    return True

if __name__ == "__main__":
    print("🧪 Testing Config Minimum Payment Usage\n")
    success = test_config_minimum_usage()
    sys.exit(0 if success else 1)