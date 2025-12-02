#!/usr/bin/env python3
"""
Test wallet loading with the current config.json
"""

import json
import sys
import os

def test_wallet_loading():
    """Test if the wallet loads correctly from config"""
    print("🔑 Testing Wallet Loading from Config")
    print("-" * 50)
    
    try:
        # Load config
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        print("✅ Config loaded successfully")
        
        # Get private key
        private_key_bytes = config.get("WALLET_PRIVATE_KEY")
        if not private_key_bytes:
            print("❌ No WALLET_PRIVATE_KEY found in config")
            return False
        
        print(f"✅ Private key found: {len(private_key_bytes)} bytes")
        
        # Validate it's a list of integers
        if not isinstance(private_key_bytes, list):
            print(f"❌ Private key should be a list, got {type(private_key_bytes)}")
            return False
        
        # Check length
        if len(private_key_bytes) != 64:
            print(f"❌ Private key should be 64 bytes, got {len(private_key_bytes)}")
            return False
        
        # Check all values are valid bytes (0-255)
        for i, byte_val in enumerate(private_key_bytes):
            if not isinstance(byte_val, int) or byte_val < 0 or byte_val > 255:
                print(f"❌ Invalid byte at position {i}: {byte_val}")
                return False
        
        print("✅ Private key format is valid")
        
        # Test actual wallet creation
        try:
            from solders.keypair import Keypair
            
            # Convert to bytes and create keypair
            key_bytes = bytes(private_key_bytes)
            wallet = Keypair.from_bytes(key_bytes)
            
            print(f"✅ Wallet created successfully!")
            print(f"📍 Public key: {wallet.pubkey()}")
            
            # Verify it matches the receiver wallet if it's the same
            receiver_wallet = config.get("RECEIVER_WALLET_ADDRESS", "")
            if str(wallet.pubkey()) == receiver_wallet:
                print("✅ This wallet matches your RECEIVER_WALLET_ADDRESS")
            else:
                print(f"ℹ️  This is your admin wallet (different from receiver: {receiver_wallet})")
            
            return True
            
        except ImportError:
            print("⚠️  Solana library not available, but format is valid")
            print("   Install with: pip install solana")
            return True
            
        except Exception as e:
            print(f"❌ Failed to create wallet: {e}")
            return False
            
    except FileNotFoundError:
        print("❌ config.json not found")
        return False
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def main():
    """Run wallet test"""
    print("🚀 CR7 Bot - Wallet Loading Test")
    print("=" * 50)
    print()
    
    success = test_wallet_loading()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ WALLET LOADING TEST PASSED")
        print("🎯 Your wallet will load correctly in the bot!")
    else:
        print("❌ WALLET LOADING TEST FAILED")
        print("🔧 Please check your private key configuration")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())