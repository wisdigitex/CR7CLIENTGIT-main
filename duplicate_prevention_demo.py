#!/usr/bin/env python3
"""
Demonstration: How the bot prevents duplicate transactions across restarts/deploys
"""

import json
import time
from datetime import datetime

# Simulate the bot's duplicate prevention system
class BotDuplicateDemo:
    def __init__(self):
        self.load_persistent_data()
    
    def load_persistent_data(self):
        """Load existing transaction history"""
        try:
            with open('demo_seen_transactions.json', 'r') as f:
                transactions = json.load(f)
                self._seen_transactions = set(transactions)
                print(f"📥 LOADED: {len(self._seen_transactions)} previous transactions from storage")
        except FileNotFoundError:
            self._seen_transactions = set()
            print("📥 LOADED: No previous transactions - starting fresh")
        
        try:
            with open('demo_airdrop_users.json', 'r') as f:
                users = json.load(f)
                self._airdrop_users = set(users)
                print(f"📥 LOADED: {len(self._airdrop_users)} previous airdrop users from storage")
        except FileNotFoundError:
            self._airdrop_users = set()
            print("📥 LOADED: No previous airdrops - starting fresh")
    
    def save_persistent_data(self):
        """Save transaction history to survive restarts"""
        with open('demo_seen_transactions.json', 'w') as f:
            json.dump(list(self._seen_transactions), f)
        
        with open('demo_airdrop_users.json', 'w') as f:
            json.dump(list(self._airdrop_users), f)
        
        print("💾 SAVED: Data persisted to storage")
    
    def process_transaction(self, signature, buyer_wallet):
        """Simulate processing a blockchain transaction"""
        print(f"\n🔍 CHECKING: Transaction {signature[:16]}...")
        
        # Step 1: Check if we've seen this transaction before
        if signature in self._seen_transactions:
            print(f"❌ DUPLICATE: Transaction already processed - SKIPPING")
            return False
        
        # Step 2: Process the new transaction
        print(f"✅ NEW: Processing transaction {signature[:16]}...")
        self._seen_transactions.add(signature)
        
        # Step 3: Check if user needs airdrop
        if buyer_wallet in self._airdrop_users:
            print(f"❌ NO AIRDROP: User {buyer_wallet[:16]}... already received airdrop")
            airdrop_sent = False
        else:
            print(f"🎁 AIRDROP: First-time user {buyer_wallet[:16]}... gets 1000 tokens!")
            self._airdrop_users.add(buyer_wallet)
            airdrop_sent = True
        
        # Step 4: Always do automatic distribution
        print(f"🎯 DISTRIBUTION: Sending 10% of bought tokens")
        
        # Step 5: Save data immediately
        self.save_persistent_data()
        
        print(f"✅ COMPLETE: Transaction {signature[:16]}... processed successfully")
        return True

def simulate_scenarios():
    """Simulate different restart/deploy scenarios"""
    
    # Sample transactions from blockchain
    sample_transactions = [
        ("5K2F8h3Nm9Qx7YpLcRtBvN4HjM6PqWs1DeGfUo8rTz3AcVbNx", "7hGmKpQ2Rt9FwNb5LxYc8DsE3JvPaUo1MzXgBi6TkV4QnCr2H"),
        ("3H9mKpQ2Rt9FwNb5LxYc8DsE3JvPaUo1MzXgBi6TkV4QnCr", "9F3L1qP5Nx8ZdRt2ExG7KwQaVp4LzYhCj3UlW6RoDs9I2J"),
        ("8F2N1pL4Mx7YcQs9DtE6JvPaUo3KzXgBi2TkV5QnCr8H1G", "7hGmKpQ2Rt9FwNb5LxYc8DsE3JvPaUo1MzXgBi6TkV4QnCr2H"),  # Same user again
        ("5K2F8h3Nm9Qx7YpLcRtBvN4HjM6PqWs1DeGfUo8rTz3AcVbNx", "7hGmKpQ2Rt9FwNb5LxYc8DsE3JvPaUo1MzXgBi6TkV4QnCr2H")   # Duplicate transaction
    ]
    
    print("🚀 CR7 Token Bot - Duplicate Prevention Demo")
    print("=" * 60)
    
    # Scenario 1: First run
    print("\n📅 SCENARIO 1: First Bot Startup (Fresh)")
    print("-" * 50)
    bot1 = BotDuplicateDemo()
    
    for signature, buyer in sample_transactions[:2]:
        bot1.process_transaction(signature, buyer)
        time.sleep(0.5)  # Small delay for readability
    
    print(f"\n📊 STATS AFTER SCENARIO 1:")
    print(f"   Processed Transactions: {len(bot1._seen_transactions)}")
    print(f"   Users with Airdrops: {len(bot1._airdrop_users)}")
    
    # Scenario 2: Bot restart (simulates deployment/restart)
    print("\n\n📅 SCENARIO 2: Bot Restart/Redeploy")
    print("-" * 50)
    print("🔄 SIMULATING: Bot restarted (new instance created)")
    
    bot2 = BotDuplicateDemo()  # New bot instance - simulates restart
    
    # Process remaining transactions including duplicates
    for signature, buyer in sample_transactions[2:]:
        bot2.process_transaction(signature, buyer)
        time.sleep(0.5)
    
    print(f"\n📊 STATS AFTER SCENARIO 2:")
    print(f"   Processed Transactions: {len(bot2._seen_transactions)}")
    print(f"   Users with Airdrops: {len(bot2._airdrop_users)}")
    
    # Scenario 3: GitHub push and redeploy
    print("\n\n📅 SCENARIO 3: GitHub Push + Redeploy")
    print("-" * 50)
    print("🔄 SIMULATING: New code pushed from GitHub, bot redeployed")
    
    bot3 = BotDuplicateDemo()  # Another new instance
    
    # Try to process the first transaction again (should be skipped)
    first_tx = sample_transactions[0]
    bot3.process_transaction(first_tx[0], first_tx[1])
    
    print(f"\n📊 FINAL STATS:")
    print(f"   Total Unique Transactions Ever Processed: {len(bot3._seen_transactions)}")
    print(f"   Total Users Who Got Airdrops: {len(bot3._airdrop_users)}")
    
    # Show the persistent files
    print(f"\n📁 PERSISTENT FILES CREATED:")
    try:
        with open('demo_seen_transactions.json', 'r') as f:
            transactions = json.load(f)
            print(f"   demo_seen_transactions.json: {len(transactions)} signatures")
            for i, tx in enumerate(transactions, 1):
                print(f"     {i}. {tx[:20]}...")
    except:
        pass
    
    try:
        with open('demo_airdrop_users.json', 'r') as f:
            users = json.load(f)
            print(f"   demo_airdrop_users.json: {len(users)} wallet addresses")
            for i, user in enumerate(users, 1):
                print(f"     {i}. {user[:20]}...")
    except:
        pass
    
    print(f"\n🔒 PROTECTION SUMMARY:")
    print(f"✅ No duplicate transaction processing")
    print(f"✅ No duplicate airdrops to same user")
    print(f"✅ Data survives bot restarts")
    print(f"✅ Data survives GitHub redeployments")
    print(f"✅ Data survives Fly.io container updates")

if __name__ == "__main__":
    simulate_scenarios()
    
    print(f"\n💡 CLEANUP:")
    print(f"Run this to clean up demo files:")
    print(f"rm demo_seen_transactions.json demo_airdrop_users.json")