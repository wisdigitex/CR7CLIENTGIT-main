#!/usr/bin/env python3
"""
Minimal test to isolate transaction construction issues
"""

import asyncio
import json
import requests
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.hash import Hash
from solders.message import Message
from solders.transaction import Transaction
from solders.instruction import Instruction, AccountMeta
import base64

async def test_simple_transaction():
    """Test the most basic possible transaction to isolate issues"""
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Create wallet from private key
    private_key_bytes = bytes(config['WALLET_PRIVATE_KEY'])
    admin_wallet = Keypair.from_bytes(private_key_bytes)
    
    print(f"✅ Admin wallet: {admin_wallet.pubkey()}")
    print(f"🔗 Using RPC: {config['QUICKNODE_RPC']}")
    
    # Check wallet balance first
    balance_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getBalance",
        "params": [str(admin_wallet.pubkey())]
    }
    
    response = requests.post(config['QUICKNODE_RPC'], json=balance_payload)
    if response.status_code == 200:
        data = response.json()
        balance_lamports = data['result']['value']
        balance_sol = balance_lamports / 1_000_000_000
        print(f"💰 Wallet balance: {balance_sol:.9f} SOL ({balance_lamports} lamports)")
        
        if balance_lamports < 5000:  # Less than 0.000005 SOL
            print("❌ Insufficient balance for transaction fees!")
            return False
    else:
        print(f"❌ Failed to get balance: {response.status_code}")
        return False
    
    # Get latest blockhash
    blockhash_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getLatestBlockhash",
        "params": [{"commitment": "finalized"}]
    }
    
    response = requests.post(config['QUICKNODE_RPC'], json=blockhash_payload)
    if response.status_code != 200:
        print(f"❌ Failed to get blockhash: {response.status_code}")
        return False
    
    data = response.json()
    if not data.get("result"):
        print(f"❌ No blockhash in response: {data}")
        return False
        
    blockhash_str = data["result"]["value"]["blockhash"]
    blockhash = Hash.from_string(blockhash_str)
    print(f"🔗 Latest blockhash: {blockhash_str}")
    
    # Create the simplest possible transaction - a memo
    memo_program_id = Pubkey.from_string("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr")
    memo_data = b"Test transaction from CR7 bot"
    
    # Create memo instruction
    memo_instruction = Instruction(
        program_id=memo_program_id,
        accounts=[],
        data=memo_data
    )
    
    # Create message
    message = Message.new_with_blockhash(
        [memo_instruction],
        admin_wallet.pubkey(),
        blockhash
    )
    
    # Create and sign transaction
    transaction = Transaction.new_unsigned(message)
    transaction.sign([admin_wallet], blockhash)
    
    expected_signature = str(transaction.signatures[0])
    print(f"🔍 Expected signature: {expected_signature}")
    
    # Serialize and send
    serialized_tx = base64.b64encode(bytes(transaction)).decode('utf-8')
    
    send_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "sendTransaction",
        "params": [
            serialized_tx,
            {
                "skipPreflight": False,
                "preflightCommitment": "finalized",
                "encoding": "base64",
                "maxRetries": 0
            }
        ]
    }
    
    print("🚀 Sending simple memo transaction...")
    response = requests.post(config['QUICKNODE_RPC'], json=send_payload)
    
    print(f"📤 Response status: {response.status_code}")
    print(f"📤 Response: {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        if "result" in data:
            returned_signature = data["result"]
            print(f"✅ Transaction accepted! Signature: {returned_signature}")
            
            if returned_signature == expected_signature:
                print("✅ SIGNATURE MATCH!")
                
                # Wait and verify
                await asyncio.sleep(5)
                
                verify_payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getTransaction",
                    "params": [
                        returned_signature,
                        {"encoding": "json", "maxSupportedTransactionVersion": 0}
                    ]
                }
                
                verify_response = requests.post(config['QUICKNODE_RPC'], json=verify_payload)
                if verify_response.status_code == 200:
                    verify_data = verify_response.json()
                    if verify_data.get("result"):
                        print("🎉 TRANSACTION FOUND ON BLOCKCHAIN!")
                        print("✅ Transaction construction is working correctly!")
                        return True
                    else:
                        print("❌ Transaction not found on blockchain")
                        return False
                else:
                    print(f"❌ Verification failed: {verify_response.status_code}")
                    return False
            else:
                print(f"❌ Signature mismatch: expected {expected_signature}, got {returned_signature}")
                return False
        elif "error" in data:
            error = data["error"]
            print(f"❌ Transaction rejected: {error}")
            return False
        else:
            print(f"❌ Unexpected response: {data}")
            return False
    else:
        print(f"❌ HTTP error: {response.status_code}")
        return False

if __name__ == "__main__":
    print("🧪 Testing basic transaction construction...")
    result = asyncio.run(test_simple_transaction())
    if result:
        print("\n🎉 SUCCESS: Basic transaction construction works!")
        print("The issue is likely in the token transfer logic, not basic transaction construction.")
    else:
        print("\n❌ FAILURE: Basic transaction construction is broken!")
        print("This confirms the issue is in our fundamental transaction construction.")