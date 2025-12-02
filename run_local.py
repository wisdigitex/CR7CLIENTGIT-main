#!/usr/bin/env python3
"""
Local runner for CR7 Token Bot
Run this script to test the bot locally before deploying
"""

import os
import sys
import subprocess
import json
from pathlib import Path

def check_dependencies():
    """Check if required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    required_packages = [
        'requests', 'telegram', 'solana', 'solders', 
        'base58', 'pytz', 'flask', 'psycopg2'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️ Missing packages: {', '.join(missing_packages)}")
        print("💡 Run: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies are installed!")
    return True

def check_config():
    """Check if config.json exists and is valid"""
    print("\n🔍 Checking configuration...")
    
    if not os.path.exists('config.json'):
        print("❌ config.json not found!")
        print("💡 Make sure config.json exists in the current directory")
        return False
    
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        required_keys = [
            'TELEGRAM_BOT_TOKEN', 'TELEGRAM_GROUP_ID', 'SOLANA_RPC',
            'WALLET_PRIVATE_KEY', 'TOKEN_MINT', 'RECEIVER_WALLET_ADDRESS'
        ]
        
        missing_keys = []
        for key in required_keys:
            if key not in config:
                missing_keys.append(key)
        
        if missing_keys:
            print(f"❌ Missing config keys: {', '.join(missing_keys)}")
            return False
        
        print("✅ Configuration is valid!")
        return True
        
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON in config.json: {e}")
        return False
    except Exception as e:
        print(f"❌ Error reading config.json: {e}")
        return False

def create_test_config():
    """Create a test configuration for local testing"""
    print("\n🔧 Creating test configuration...")
    
    test_config = {
        "TELEGRAM_BOT_TOKEN": "YOUR_BOT_TOKEN_HERE",
        "TELEGRAM_GROUP_ID": "@your_test_group",
        "TELEGRAM_PRIVATE_GROUP_ID": "-1001234567890",
        "USE_PRIVATE_GROUP": False,
        "SOLANA_RPC": "https://api.mainnet-beta.solana.com",
        "QUICKNODE_RPC": "https://api.mainnet-beta.solana.com",
        "WEBHOOK_MODE": False,
        "WEBHOOK_PORT": 5000,
        "WEBHOOK_HOST": "0.0.0.0",
        "WALLET_PRIVATE_KEY": [1, 2, 3, 4, 5],
        "TOKEN_MINT": "9FwBttHVkmTGECS8oveN26RTQYS4pjbyKf4K3C1jJZ7o",
        "TOKEN_SYMBOL": "CR7",
        "AIRDROP_AMOUNT": 0,
        "ALLOW_ONE_AIRDROP_PER_USER": True,
        "USDC_MINT": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
        "DISTRIBUTION_RATIO": 0.1,
        "MIN_DISTRIBUTION": 1385,
        "MAX_DISTRIBUTION": 100000000000,
        "TOKEN_PRICE_PER_SOL": 7000,
        "BONUS_TIER_1_SOL": 1.0,
        "BONUS_TIER_1_PERCENTAGE": 0.10,
        "BONUS_TIER_2_SOL": 5.0,
        "BONUS_TIER_2_PERCENTAGE": 0.35,
        "RECEIVER_WALLET_ADDRESS": "DrgxvHQb9DzgBG5YkP8FyeFAbJp2M54XTzuubt3QfDZP",
        "MIN_PAYMENT_SOL": 0.198,
        "CHECK_INTERVAL": 5,
        "MAX_TRANSACTIONS_PER_CHECK": 30,
        "RATE_LIMIT_DELAY": 0.1,
        "BUY_BUTTON_LINK": "https://cr7officialsol.com/",
        "CR7_IMAGE_URL": "https://i.postimg.cc/T19cTg5Q/93d39fc3-ac6f-4c94-a324-72feee1c2b29.jpg",
        "PRESALE_END_DATE": "2026-09-06 23:59:59",
        "PRESALE_TIMEZONE": "UTC",
        "CONTEST_TARGET_SOL": 150,
        "CONTEST_END_DATE": "2025-10-07 00:00:00",
        "ENABLE_CONTEST": True,
        "USE_DATABASE_STORAGE": False
    }
    
    with open('test_config.json', 'w') as f:
        json.dump(test_config, f, indent=2)
    
    print("✅ Created test_config.json")
    print("💡 Edit test_config.json with your actual values before running")

def run_bot():
    """Run the bot locally"""
    print("\n🚀 Starting bot locally...")
    
    try:
        # Run the bot
        result = subprocess.run([sys.executable, 'real_monitoring_bot.py'], 
                              capture_output=False, text=True)
        
        if result.returncode == 0:
            print("✅ Bot finished successfully")
        else:
            print(f"❌ Bot exited with code {result.returncode}")
            
    except KeyboardInterrupt:
        print("\n⏹️ Bot stopped by user")
    except Exception as e:
        print(f"❌ Error running bot: {e}")

def main():
    """Main function"""
    print("🤖 CR7 Token Bot - Local Runner")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not os.path.exists('real_monitoring_bot.py'):
        print("❌ real_monitoring_bot.py not found!")
        print("💡 Make sure you're in the correct directory")
        return
    
    # Check dependencies
    if not check_dependencies():
        print("\n❌ Dependencies check failed!")
        print("💡 Install dependencies first: pip install -r requirements.txt")
        return
    
    # Check configuration
    if not check_config():
        print("\n❌ Configuration check failed!")
        print("💡 Creating test configuration...")
        create_test_config()
        print("\n📝 Please edit test_config.json with your actual values:")
        print("   - TELEGRAM_BOT_TOKEN: Your bot token from @BotFather")
        print("   - TELEGRAM_GROUP_ID: Your group ID (e.g., @your_group)")
        print("   - WALLET_PRIVATE_KEY: Your wallet private key")
        print("   - Other settings as needed")
        print("\n💡 Then run: python run_local.py")
        return
    
    # Ask user if they want to run
    print("\n" + "=" * 50)
    response = input("🚀 Ready to start the bot? (y/n): ").lower().strip()
    
    if response in ['y', 'yes']:
        run_bot()
    else:
        print("👋 Bot not started. Run this script again when ready!")

if __name__ == "__main__":
    main()
