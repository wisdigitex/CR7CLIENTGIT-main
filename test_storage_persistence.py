#!/usr/bin/env python3
"""
Test Railway storage persistence and duplicate prevention
"""

import os
import time
from railway_utils import RailwayStorage

def test_duplicate_prevention():
    """Test that duplicate prevention works across restarts"""
    print("🔒 Testing Duplicate Prevention with Railway Storage")
    print("-" * 60)
    
    # Create storage instance
    storage = RailwayStorage()
    
    # Simulate processing some transactions
    test_transactions = {
        "tx_001_first_payment",
        "tx_002_second_payment", 
        "tx_003_third_payment"
    }
    
    print(f"💾 Saving {len(test_transactions)} transactions...")
    success = storage.save_processed_transactions(test_transactions)
    if success:
        print("✅ Transactions saved successfully")
    else:
        print("❌ Failed to save transactions")
        return False
    
    # Simulate bot restart - create new storage instance
    print("\n🔄 Simulating bot restart...")
    new_storage = RailwayStorage()
    
    # Load previously processed transactions
    loaded_transactions = new_storage.load_processed_transactions()
    print(f"📥 Loaded {len(loaded_transactions)} transactions")
    
    # Verify all transactions were preserved
    if loaded_transactions == test_transactions:
        print("✅ All transactions preserved across restart!")
        
        # Test duplicate detection
        print("\n🔍 Testing duplicate detection...")
        
        # Try to process a duplicate transaction
        duplicate_tx = "tx_002_second_payment"  # This should be detected as duplicate
        new_tx = "tx_004_new_payment"  # This should be new
        
        if duplicate_tx in loaded_transactions:
            print(f"✅ Duplicate detected: {duplicate_tx}")
        else:
            print(f"❌ Failed to detect duplicate: {duplicate_tx}")
            return False
        
        if new_tx not in loaded_transactions:
            print(f"✅ New transaction identified: {new_tx}")
        else:
            print(f"❌ New transaction incorrectly flagged as duplicate: {new_tx}")
            return False
        
        # Add the new transaction and save
        updated_transactions = loaded_transactions.copy()
        updated_transactions.add(new_tx)
        new_storage.save_processed_transactions(updated_transactions)
        
        # Verify the update
        final_transactions = new_storage.load_processed_transactions()
        if len(final_transactions) == len(test_transactions) + 1:
            print("✅ New transaction added successfully")
        else:
            print("❌ Failed to add new transaction")
            return False
        
        return True
    else:
        print("❌ Transaction data not preserved")
        print(f"Expected: {test_transactions}")
        print(f"Got: {loaded_transactions}")
        return False

def test_file_persistence():
    """Test that files actually persist on disk"""
    print("\n📁 Testing File Persistence...")
    print("-" * 60)
    
    storage = RailwayStorage()
    
    # Save some data
    test_data = {"user1": {"payments": 3, "total_sol": 5.5}}
    success = storage.save_user_data(test_data)
    
    if not success:
        print("❌ Failed to save user data")
        return False
    
    # Check if file exists
    data_dir = "data"
    user_file = os.path.join(data_dir, "user_data.json")
    
    if os.path.exists(user_file):
        print(f"✅ File created: {user_file}")
        
        # Check file size
        file_size = os.path.getsize(user_file)
        print(f"📊 File size: {file_size} bytes")
        
        if file_size > 0:
            print("✅ File contains data")
        else:
            print("❌ File is empty")
            return False
    else:
        print(f"❌ File not found: {user_file}")
        return False
    
    # Load data back
    loaded_data = storage.load_user_data()
    
    if loaded_data == test_data:
        print("✅ Data loaded correctly from file")
        return True
    else:
        print("❌ Data mismatch after loading")
        return False

def main():
    """Run storage persistence tests"""
    print("🚀 Railway Storage Persistence Test")
    print("=" * 60)
    
    tests = [
        ("Duplicate Prevention", test_duplicate_prevention),
        ("File Persistence", test_file_persistence)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        try:
            print(f"\n🧪 Running {test_name} Test...")
            if test_func():
                passed += 1
                print(f"✅ {test_name} - PASSED")
            else:
                print(f"❌ {test_name} - FAILED")
        except Exception as e:
            print(f"❌ {test_name} - ERROR: {e}")
    
    print("\n" + "=" * 60)
    print(f"🎯 Storage Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ Railway storage is fully functional!")
        print("\n🛡️ Duplicate Prevention Features:")
        print("• ✅ Transactions persist across restarts")
        print("• ✅ Duplicate detection works correctly") 
        print("• ✅ New transactions are properly added")
        print("• ✅ Files are created and maintained")
        print("\n🚂 Ready for Railway deployment!")
    else:
        print("❌ Some storage issues found")
        return 1
    
    # Cleanup test files
    try:
        import shutil
        if os.path.exists("data"):
            shutil.rmtree("data")
        print("🧹 Test cleanup complete")
    except:
        pass
    
    return 0

if __name__ == "__main__":
    exit(main())