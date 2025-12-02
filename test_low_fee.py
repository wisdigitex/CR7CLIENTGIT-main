#!/usr/bin/env python3
"""
Test the low priority fee of 0.000005 SOL (5,000 micro-lamports)
"""

import asyncio
import json
import requests
import time
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.hash import Hash
from solders.message import Message
from solders.transaction import Transaction
from solders.instruction import Instruction
from solders.compute_budget import set_compute_unit_limit, set_compute_unit_price
import base64

async def test_low_fee():
    """Test with the requested low fee of 0.000005 SOL"""
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Create wallet
    private_key_bytes = bytes(config['WALLET_PRIVATE_KEY'])
    admin_wallet = Keypair.from_bytes(private_key_bytes)
    
    print(f"🧪 Testing LOW PRIORITY FEE: 0.000005 SOL (5,000 micro-lamports)")
    print(f"✅ Admin wallet: {admin_wallet.pubkey()}")
    print(f"🔗 Using RPC: {config['QUICKNODE_RPC']}")
    
    # Check balance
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
        print(f"💰 Wallet balance: {balance_sol:.9f} SOL")
    
    # Get latest blockhash
    blockhash_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getLatestBlockhash",
        "params": [{"commitment": "confirmed"}]
    }
    
    response = requests.post(config['QUICKNODE_RPC'], json=blockhash_payload)
    data = response.json()
    blockhash_str = data["result"]["value"]["blockhash"]
    blockhash = Hash.from_string(blockhash_str)
    
    print(f"🔗 Blockhash: {blockhash_str}")
    
    # Create memo instruction with low priority fee
    memo_program_id = Pubkey.from_string("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr")
    memo_data = f"LowFee {int(time.time())}".encode()
    
    low_priority_fee = 5_000  # 0.000005 SOL
    
    instructions = [
        set_compute_unit_limit(200_000),  # Standard compute limit
        set_compute_unit_price(low_priority_fee),  # Low priority fee: 5,000 micro-lamports
        Instruction(
            program_id=memo_program_id,
            accounts=[],
            data=memo_data
        )
    ]
    
    print(f"💰 Priority fee: {low_priority_fee:,} micro-lamports (0.000005 SOL)")
    print(f"📝 Instructions: {len(instructions)} (compute budget + memo)")
    
    # Create and sign
    message = Message.new_with_blockhash(instructions, admin_wallet.pubkey(), blockhash)
    transaction = Transaction.new_unsigned(message)
    transaction.sign([admin_wallet], blockhash)
    
    signature = str(transaction.signatures[0])
    print(f"🔏 Transaction signature: {signature}")
    
    # Serialize
    serialized_tx = base64.b64encode(bytes(transaction)).decode('utf-8')
    
    # Send transaction
    send_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "sendTransaction",
        "params": [
            serialized_tx,
            {
                "skipPreflight": False,
                "preflightCommitment": "confirmed",
                "encoding": "base64",
                "maxRetries": 3
            }
        ]
    }
    
    print("🚀 Sending LOW FEE transaction...")
    start_time = time.time()
    response = requests.post(config['QUICKNODE_RPC'], json=send_payload)
    
    print(f"📤 Response ({response.status_code}): {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        if "result" in data:
            returned_sig = data["result"]
            print(f"✅ Transaction accepted: {returned_sig}")
            
            if returned_sig == signature:
                print("✅ SIGNATURE MATCH!")
                
                # Poll for confirmation with extended timeout
                print("\n🔍 Polling for LOW FEE transaction (extended timeout)...")
                
                for poll in range(60):  # 60 polls = 30 seconds
                    await asyncio.sleep(0.5)
                    
                    verify_payload = {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "getTransaction",
                        "params": [
                            signature,
                            {
                                "encoding": "json",
                                "commitment": "confirmed",
                                "maxSupportedTransactionVersion": 0
                            }
                        ]
                    }
                    
                    verify_response = requests.post(config['QUICKNODE_RPC'], json=verify_payload)
                    if verify_response.status_code == 200:
                        verify_data = verify_response.json()
                        if verify_data.get("result"):
                            elapsed = time.time() - start_time
                            print(f"🎉 LOW FEE TRANSACTION FOUND after {elapsed:.2f}s!")
                            
                            tx_data = verify_data["result"]
                            meta = tx_data.get("meta", {})
                            print(f"📊 Slot: {tx_data.get('slot')}")
                            print(f"📊 Fee paid: {meta.get('fee', 'unknown')} lamports")
                            
                            if meta.get('err'):
                                print(f"❌ Transaction error: {meta['err']}")
                                return False
                            else:
                                print(f"✅ Transaction successful!")
                                return True
                    
                    if poll % 10 == 9:  # Every 5 seconds
                        elapsed = time.time() - start_time
                        print(f"⏳ Poll {poll+1}/60 - {elapsed:.1f}s elapsed")
                
                print(f"❌ Low fee transaction not found after 30 seconds")
                print("💡 This suggests the low fee is insufficient for current network conditions")
                return False
                
            else:
                print(f"❌ Signature mismatch!")
                return False
        elif "error" in data:
            print(f"❌ Transaction rejected: {data['error']}")
            return False
    else:
        print(f"❌ HTTP error: {response.status_code}")
        return False

if __name__ == "__main__":
    print("🧪 Testing with LOW PRIORITY FEE: 0.000005 SOL...")
    print("⚠️  This fee is 1,800x lower than what worked in our high-fee test")
    print("📊 Current network TPS is high (~3,200), so low fees may be dropped")
    print()
    
    result = asyncio.run(test_low_fee())
    if result:
        print("\n🎉 SURPRISING SUCCESS: Low fee worked!")
        print("✅ The 0.000005 SOL fee is sufficient for current network conditions")
        print("💰 Your bot will work with very cheap transaction fees!")
    else:
        print("\n❌ EXPECTED FAILURE: Low fee didn't work")
        print("💡 Network congestion requires higher fees for transaction inclusion")
        print("🔧 Consider using a higher fee like 0.001 SOL for reliable operation")