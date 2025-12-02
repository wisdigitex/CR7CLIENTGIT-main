#!/usr/bin/env python3
"""
Debug transaction structure to see what we're actually sending
"""

import json
import requests
import base64
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.hash import Hash
from solders.message import Message
from solders.transaction import Transaction
from solders.instruction import Instruction

def debug_transaction():
    """Debug what our transaction actually looks like"""
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Create wallet
    private_key_bytes = bytes(config['WALLET_PRIVATE_KEY'])
    admin_wallet = Keypair.from_bytes(private_key_bytes)
    
    print(f"🔍 Admin wallet: {admin_wallet.pubkey()}")
    
    # Get latest blockhash
    blockhash_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getLatestBlockhash",
        "params": [{"commitment": "finalized"}]
    }
    
    response = requests.post(config['QUICKNODE_RPC'], json=blockhash_payload)
    data = response.json()
    blockhash_str = data["result"]["value"]["blockhash"]
    blockhash = Hash.from_string(blockhash_str)
    
    print(f"🔗 Blockhash: {blockhash_str}")
    
    # Create memo instruction
    memo_program_id = Pubkey.from_string("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr")
    memo_data = b"Debug test"
    
    memo_instruction = Instruction(
        program_id=memo_program_id,
        accounts=[],
        data=memo_data
    )
    
    print(f"📝 Memo instruction:")
    print(f"   Program ID: {memo_instruction.program_id}")
    print(f"   Accounts: {memo_instruction.accounts}")
    print(f"   Data: {memo_instruction.data}")
    
    # Create message
    message = Message.new_with_blockhash(
        [memo_instruction],
        admin_wallet.pubkey(),
        blockhash
    )
    
    print(f"\n📋 Message:")
    print(f"   Instructions: {len(message.instructions)}")
    print(f"   Account keys: {message.account_keys}")
    print(f"   Recent blockhash: {message.recent_blockhash}")
    print(f"   Header: {message.header}")
    
    # Create and sign transaction
    transaction = Transaction.new_unsigned(message)
    transaction.sign([admin_wallet], blockhash)
    
    print(f"\n🔏 Transaction:")
    print(f"   Signatures: {transaction.signatures}")
    print(f"   Message: {transaction.message}")
    
    # Serialize
    serialized_tx = base64.b64encode(bytes(transaction)).decode('utf-8')
    print(f"\n📦 Serialized (first 100 chars): {serialized_tx[:100]}...")
    print(f"📦 Serialized length: {len(serialized_tx)} characters")
    
    # Try to simulate instead of send
    simulate_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "simulateTransaction",
        "params": [
            serialized_tx,
            {
                "sigVerify": True,  # Enable signature verification
                "replaceRecentBlockhash": False,  # Don't replace blockhash
                "commitment": "finalized",
                "encoding": "base64"
            }
        ]
    }
    
    print("\n🎮 Simulating transaction with signature verification...")
    response = requests.post(config['QUICKNODE_RPC'], json=simulate_payload)
    
    print(f"📤 Simulation response: {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        if "result" in data:
            result = data["result"]
            if result.get("err"):
                print(f"❌ Simulation error: {result['err']}")
            else:
                print("✅ Simulation successful!")
                print(f"   Logs: {result.get('logs', [])}")
        else:
            print(f"❌ No result in simulation: {data}")

if __name__ == "__main__":
    debug_transaction()