#!/usr/bin/env python3
"""
Demo script to show how the bot stores and retrieves transaction history
"""

import json
import os
from datetime import datetime

def check_storage_files():
    """Check what data is stored in the persistent storage files"""
    print("=" * 60)
    print("🔍 CR7 Token Bot - Storage Demo")
    print("=" * 60)
    print()
    
    # Check seen transactions for real monitoring bot
    try:
        with open('seen_transactions.json', 'r') as f:
            transactions = json.load(f)
            print(f"📊 Real Monitoring Bot - Seen Transactions: {len(transactions)}")
            if transactions:
                print(f"   Latest: {transactions[-1][:16]}...")
                print(f"   Oldest: {transactions[0][:16]}...")
            print()
    except FileNotFoundError:
        print("📊 Real Monitoring Bot - No transaction history found")
        print()
    
    # Check airdrop users for real monitoring bot
    try:
        with open('airdrop_users.json', 'r') as f:
            users = json.load(f)
            print(f"🎁 Real Monitoring Bot - Airdrop Users: {len(users)}")
            if users:
                print(f"   Latest: {users[-1][:16]}...")
                if len(users) > 1:
                    print(f"   First:  {users[0][:16]}...")
            print()
    except FileNotFoundError:
        print("🎁 Real Monitoring Bot - No airdrop history found")
        print()
    
    # Check seen transactions for advanced bot
    try:
        with open('seen_transactions_advanced.json', 'r') as f:
            transactions = json.load(f)
            print(f"📊 Advanced Bot - Seen Transactions: {len(transactions)}")
            if transactions:
                print(f"   Latest: {transactions[-1][:16]}...")
                print(f"   Oldest: {transactions[0][:16]}...")
            print()
    except FileNotFoundError:
        print("📊 Advanced Bot - No transaction history found")
        print()
    
    # Check airdrop users for advanced bot
    try:
        with open('airdrop_users_advanced.json', 'r') as f:
            users = json.load(f)
            print(f"🎁 Advanced Bot - Airdrop Users: {len(users)}")
            if users:
                print(f"   Latest: {users[-1][:16]}...")
                if len(users) > 1:
                    print(f"   First:  {users[0][:16]}...")
            print()
    except FileNotFoundError:
        print("🎁 Advanced Bot - No airdrop history found")
        print()

def simulate_storage():
    """Simulate how the bot stores data"""
    print("🧪 Simulating Bot Storage Process:")
    print("-" * 40)
    
    # Simulate processing a transaction
    fake_signature = "5K2F8h3Nm9Qx7YpLcRtBvN4HjM6PqWs1DeGfUo8rTz3AcVbNx"
    fake_user = "7hGmKpQ2Rt9FwNb5LxYc8DsE3JvPaUo1MzXgBi6TkV4QnCr2H"
    
    # Load existing data or create new
    try:
        with open('demo_transactions.json', 'r') as f:
            seen_transactions = set(json.load(f))
    except FileNotFoundError:
        seen_transactions = set()
    
    try:
        with open('demo_airdrop_users.json', 'r') as f:
            airdrop_users = set(json.load(f))
    except FileNotFoundError:
        airdrop_users = set()
    
    print(f"📊 Before Processing:")
    print(f"   Seen Transactions: {len(seen_transactions)}")
    print(f"   Airdrop Users: {len(airdrop_users)}")
    print()
    
    # Check if transaction was already processed
    if fake_signature in seen_transactions:
        print(f"❌ Transaction {fake_signature[:16]}... already processed - SKIPPING")
    else:
        print(f"✅ New transaction {fake_signature[:16]}... - PROCESSING")
        seen_transactions.add(fake_signature)
        
        # Check if user needs airdrop
        if fake_user in airdrop_users:
            print(f"❌ User {fake_user[:16]}... already got airdrop - NO AIRDROP")
        else:
            print(f"🎁 First-time user {fake_user[:16]}... - GIVING AIRDROP")
            airdrop_users.add(fake_user)
    
    # Save updated data
    with open('demo_transactions.json', 'w') as f:
        json.dump(list(seen_transactions), f)
    
    with open('demo_airdrop_users.json', 'w') as f:
        json.dump(list(airdrop_users), f)
    
    print(f"📊 After Processing:")
    print(f"   Seen Transactions: {len(seen_transactions)}")
    print(f"   Airdrop Users: {len(airdrop_users)}")
    print()
    print("✅ Data saved to demo_transactions.json and demo_airdrop_users.json")
    print()

def explain_storage_system():
    """Explain how the storage system works"""
    print("📚 How the Bot Storage System Works:")
    print("-" * 40)
    print()
    
    print("🔄 TRANSACTION PROCESSING:")
    print("1. Bot gets new transaction signature from blockchain")
    print("2. Checks if signature exists in seen_transactions.json")
    print("3. If NEW → Process transaction + Add to file")
    print("4. If SEEN → Skip processing (prevents duplicates)")
    print()
    
    print("🎁 AIRDROP TRACKING:")
    print("1. Bot identifies buyer wallet address")
    print("2. Checks if address exists in airdrop_users.json")
    print("3. If NEW USER → Give airdrop + Add to file")
    print("4. If EXISTING → No airdrop (one per user)")
    print()
    
    print("💾 PERSISTENT STORAGE:")
    print("📁 seen_transactions.json - All processed transaction signatures")
    print("📁 airdrop_users.json - All wallet addresses that got airdrops")
    print("📁 seen_transactions_advanced.json - Advanced bot transactions")
    print("📁 airdrop_users_advanced.json - Advanced bot airdrops")
    print()
    
    print("🔒 BENEFITS:")
    print("✅ Prevents duplicate processing after bot restart")
    print("✅ Ensures one airdrop per user permanently") 
    print("✅ Maintains transaction history across sessions")
    print("✅ Allows investigation of past payments")
    print("✅ Prevents abuse and duplicate rewards")
    print()

if __name__ == "__main__":
    check_storage_files()
    simulate_storage()
    explain_storage_system()
    
    print("=" * 60)
    print("💡 To check real bot data, run this script after the bot has processed some transactions")
    print("=" * 60)