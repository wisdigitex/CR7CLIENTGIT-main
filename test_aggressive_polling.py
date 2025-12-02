#!/usr/bin/env python3
"""
Aggressive polling test to see if transactions appear with delay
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
import base64

async def aggressive_transaction_test():
    """Send transaction and poll aggressively for confirmation"""
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Create wallet
    private_key_bytes = bytes(config['WALLET_PRIVATE_KEY'])
    admin_wallet = Keypair.from_bytes(private_key_bytes)
    
    print(f"🔍 Admin wallet: {admin_wallet.pubkey()}")
    
    # Get latest blockhash with confirmed commitment for faster inclusion
    blockhash_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getLatestBlockhash",
        "params": [{"commitment": "confirmed"}]  # Use confirmed instead of finalized
    }
    
    response = requests.post(config['QUICKNODE_RPC'], json=blockhash_payload)
    data = response.json()
    blockhash_str = data["result"]["value"]["blockhash"]
    blockhash = Hash.from_string(blockhash_str)
    
    print(f"🔗 Blockhash: {blockhash_str}")
    
    # Create simple memo
    memo_program_id = Pubkey.from_string("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr")
    memo_data = f"Test {int(time.time())}".encode()  # Unique memo with timestamp
    
    memo_instruction = Instruction(
        program_id=memo_program_id,
        accounts=[],
        data=memo_data
    )
    
    # Create and sign
    message = Message.new_with_blockhash([memo_instruction], admin_wallet.pubkey(), blockhash)
    transaction = Transaction.new_unsigned(message)
    transaction.sign([admin_wallet], blockhash)
    
    signature = str(transaction.signatures[0])
    print(f"🔏 Transaction signature: {signature}")
    
    # Serialize
    serialized_tx = base64.b64encode(bytes(transaction)).decode('utf-8')
    
    # Send with more aggressive settings
    send_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "sendTransaction",
        "params": [
            serialized_tx,
            {
                "skipPreflight": False,
                "preflightCommitment": "confirmed",  # Use confirmed
                "encoding": "base64",
                "maxRetries": 3  # Allow some retries
            }
        ]
    }
    
    print("🚀 Sending transaction...")
    start_time = time.time()
    response = requests.post(config['QUICKNODE_RPC'], json=send_payload)
    send_time = time.time()
    
    print(f"📤 Send response ({response.status_code}): {response.text}")
    print(f"⏱️ Send took: {(send_time - start_time)*1000:.1f}ms")
    
    if response.status_code == 200:
        data = response.json()
        if "result" in data:
            returned_sig = data["result"]
            print(f"✅ Transaction accepted: {returned_sig}")
            
            if returned_sig != signature:
                print(f"❌ Signature mismatch!")
                return False
            
            # Aggressive polling with different commitment levels
            print("\n🔍 Starting aggressive polling...")
            
            commitments = ["processed", "confirmed", "finalized"]
            max_polls = 30
            
            for poll in range(max_polls):
                poll_start = time.time()
                
                for commitment in commitments:
                    verify_payload = {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "getTransaction",
                        "params": [
                            signature,
                            {
                                "encoding": "json",
                                "commitment": commitment,
                                "maxSupportedTransactionVersion": 0
                            }
                        ]
                    }
                    
                    verify_response = requests.post(config['QUICKNODE_RPC'], json=verify_payload)
                    if verify_response.status_code == 200:
                        verify_data = verify_response.json()
                        if verify_data.get("result"):
                            elapsed = time.time() - start_time
                            print(f"🎉 FOUND at poll {poll+1} with {commitment} commitment!")
                            print(f"⏱️ Total time: {elapsed:.2f}s")
                            print(f"✅ Transaction confirmed on blockchain!")
                            
                            # Show transaction details
                            tx_data = verify_data["result"]
                            print(f"📊 Slot: {tx_data.get('slot')}")
                            print(f"📊 Block time: {tx_data.get('blockTime')}")
                            if tx_data.get('meta', {}).get('err'):
                                print(f"❌ Transaction error: {tx_data['meta']['err']}")
                            else:
                                print(f"✅ Transaction successful!")
                                
                            return True
                
                # Wait between polls
                await asyncio.sleep(0.5)  # Poll every 500ms
                
                if poll % 5 == 4:  # Every 5 polls
                    elapsed = time.time() - start_time
                    print(f"⏳ Poll {poll+1}/{max_polls} - {elapsed:.1f}s elapsed")
            
            print(f"❌ Transaction not found after {max_polls} polls")
            return False
            
        elif "error" in data:
            print(f"❌ Transaction rejected: {data['error']}")
            return False
    else:
        print(f"❌ HTTP error: {response.status_code}")
        return False

if __name__ == "__main__":
    print("🧪 Testing with aggressive polling...")
    result = asyncio.run(aggressive_transaction_test())
    if result:
        print("\n🎉 SUCCESS: Transaction found on blockchain!")
    else:
        print("\n❌ FAILURE: Transaction still not appearing!")