#!/usr/bin/env python3
"""
Test with very high priority fees and network status checking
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
from solders.instruction import Instruction, AccountMeta
from solders.compute_budget import set_compute_unit_limit, set_compute_unit_price
import base64

async def high_priority_test():
    """Test with very high priority fees"""
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Create wallet
    private_key_bytes = bytes(config['WALLET_PRIVATE_KEY'])
    admin_wallet = Keypair.from_bytes(private_key_bytes)
    
    print(f"🔍 Admin wallet: {admin_wallet.pubkey()}")
    
    # Check network status first
    print("\n📊 Checking network status...")
    
    # Get recent performance samples
    perf_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getRecentPerformanceSamples",
        "params": [5]
    }
    
    response = requests.post(config['QUICKNODE_RPC'], json=perf_payload)
    if response.status_code == 200:
        perf_data = response.json().get("result", [])
        if perf_data:
            latest = perf_data[0]
            print(f"📊 Network TPS: {latest.get('numTransactions', 0) / latest.get('samplePeriodSecs', 1):.1f}")
            print(f"📊 Slot: {latest.get('slot')}")
        
    # Get priority fee recommendations
    priority_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getPriorityFeeEstimate",
        "params": [{
            "accountKeys": [str(admin_wallet.pubkey())],
            "options": {
                "priorityLevel": "VeryHigh"
            }
        }]
    }
    
    response = requests.post(config['QUICKNODE_RPC'], json=priority_payload)
    if response.status_code == 200:
        fee_data = response.json()
        if "result" in fee_data:
            recommended_fee = fee_data["result"].get("priorityFeeEstimate", 100000)
            print(f"💰 Recommended VeryHigh priority fee: {recommended_fee} micro-lamports")
        else:
            recommended_fee = 500000  # 0.5 milli-lamports fallback
            print(f"💰 Using fallback priority fee: {recommended_fee} micro-lamports")
    else:
        recommended_fee = 500000  # 0.5 milli-lamports fallback
        print(f"💰 Using fallback priority fee: {recommended_fee} micro-lamports")
    
    # Use even higher fee for testing
    ultra_high_fee = int(max(recommended_fee * 3, 1000000))  # At least 1 milli-lamport
    print(f"🚀 Using ultra-high priority fee: {ultra_high_fee} micro-lamports")
    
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
    
    # Create instructions with very high priority fees
    memo_program_id = Pubkey.from_string("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr")
    memo_data = f"HighPriority {int(time.time())}".encode()
    
    instructions = [
        set_compute_unit_limit(800_000),  # Very high compute limit
        set_compute_unit_price(ultra_high_fee),  # Ultra high priority fee
        Instruction(
            program_id=memo_program_id,
            accounts=[],
            data=memo_data
        )
    ]
    
    print(f"📝 Instructions: {len(instructions)} (compute budget + memo)")
    
    # Create and sign
    message = Message.new_with_blockhash(instructions, admin_wallet.pubkey(), blockhash)
    transaction = Transaction.new_unsigned(message)
    transaction.sign([admin_wallet], blockhash)
    
    signature = str(transaction.signatures[0])
    print(f"🔏 Transaction signature: {signature}")
    
    # Serialize
    serialized_tx = base64.b64encode(bytes(transaction)).decode('utf-8')
    
    # Send with aggressive settings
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
                "maxRetries": 5  # More retries
            }
        ]
    }
    
    print("🚀 Sending high-priority transaction...")
    start_time = time.time()
    response = requests.post(config['QUICKNODE_RPC'], json=send_payload)
    
    print(f"📤 Response ({response.status_code}): {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        if "result" in data:
            returned_sig = data["result"]
            print(f"✅ Transaction accepted: {returned_sig}")
            
            # Quick polling for high-priority transaction
            print("\n🔍 Polling for high-priority transaction...")
            
            for poll in range(20):  # 20 polls = 10 seconds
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
                        print(f"🎉 HIGH-PRIORITY TRANSACTION FOUND after {elapsed:.2f}s!")
                        
                        tx_data = verify_data["result"]
                        meta = tx_data.get("meta", {})
                        print(f"📊 Slot: {tx_data.get('slot')}")
                        print(f"📊 Fee paid: {meta.get('fee', 'unknown')} lamports")
                        
                        if meta.get('err'):
                            print(f"❌ Transaction error: {meta['err']}")
                        else:
                            print(f"✅ Transaction successful!")
                            
                        return True
                
                if poll % 4 == 3:  # Every 2 seconds
                    elapsed = time.time() - start_time
                    print(f"⏳ Poll {poll+1}/20 - {elapsed:.1f}s elapsed")
            
            print(f"❌ High-priority transaction not found after 10 seconds")
            return False
            
        elif "error" in data:
            print(f"❌ Transaction rejected: {data['error']}")
            return False
    else:
        print(f"❌ HTTP error: {response.status_code}")
        return False

if __name__ == "__main__":
    print("🧪 Testing with ultra-high priority fees...")
    result = asyncio.run(high_priority_test())
    if result:
        print("\n🎉 SUCCESS: High-priority transaction worked!")
        print("The issue was likely low priority fees causing transaction drops.")
    else:
        print("\n❌ FAILURE: Even high-priority transactions aren't working!")
        print("This suggests a deeper RPC or network issue.")