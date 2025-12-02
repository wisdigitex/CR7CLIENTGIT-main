#!/usr/bin/env python3
"""
Convert Base58 private key to byte array format for config.json
"""

def convert_base58_to_bytes(base58_key):
    """Convert Base58 private key to byte array"""
    try:
        import base58
        # Decode Base58 to bytes
        key_bytes = base58.b58decode(base58_key)
        # Convert to list of integers for JSON
        return list(key_bytes)
    except ImportError:
        print("❌ base58 library not installed. Installing...")
        import subprocess
        subprocess.check_call(["pip", "install", "base58"])
        import base58
        key_bytes = base58.b58decode(base58_key)
        return list(key_bytes)

def main():
    """Convert the provided Base58 key"""
    base58_key = "J5npGhivSiFghJPfd9do6H2cAvmGQyxfgDLto5aCiYqdHp6Nk7khSD9yebjWqkPnsQsaf9qYMxF1N9nfcKSKHdC"
    
    print("🔑 Converting Base58 Private Key to Byte Array")
    print("-" * 50)
    print(f"Input (Base58): {base58_key}")
    
    try:
        byte_array = convert_base58_to_bytes(base58_key)
        print(f"Output (Byte Array): {byte_array}")
        print(f"Array Length: {len(byte_array)} bytes")
        
        # Validate it's the correct length for Solana (should be 64 bytes)
        if len(byte_array) == 64:
            print("✅ Valid Solana private key length (64 bytes)")
        else:
            print(f"⚠️ Warning: Expected 64 bytes, got {len(byte_array)}")
        
        print("\n📋 Copy this to your config.json:")
        print(f'"WALLET_PRIVATE_KEY": {byte_array},')
        
    except Exception as e:
        print(f"❌ Error converting key: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())