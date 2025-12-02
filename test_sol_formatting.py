#!/usr/bin/env python3
"""
Test script to verify SOL amount formatting displays with 1 decimal place
"""

def test_sol_formatting():
    """Test various SOL amounts to verify 1 decimal place formatting"""
    print("🔍 Testing SOL amount formatting with 1 decimal place...")
    
    # Test various SOL amounts
    test_amounts = [40.0, 0.2, 0.198, 18.63890000000001, 150.0, 5.999, 1.0001]
    
    for amount in test_amounts:
        # Test the .1f formatting (what we changed to)
        formatted_1_decimal = f"{amount:.1f}"
        
        # Test the old .4f formatting (for comparison)
        formatted_4_decimal = f"{amount:.4f}"
        
        print(f"Amount: {amount:>15} → 1 decimal: {formatted_1_decimal:>6} SOL | Old 4 decimal: {formatted_4_decimal:>10} SOL")
    
    print("\n🏆 Contest Progress Example:")
    current_spent = 18.63890000000001
    target = 150.0
    
    # New format with 1 decimal
    message_new = f"• Total Spent: {current_spent:.1f} / {target:.1f} SOL"
    print(f"NEW: {message_new}")
    
    # Old format with 4 decimals (for comparison)
    message_old = f"• Total Spent: {current_spent:.4f} / {target:.1f} SOL"
    print(f"OLD: {message_old}")
    
    print("\n💰 Purchase Alert Example:")
    purchase_amount = 0.2
    
    # New format with 1 decimal
    message_new = f"• 💰 Spent: {purchase_amount:.1f} SOL"
    print(f"NEW: {message_new}")
    
    # Old format with 2 decimals (for comparison)
    message_old = f"• 💰 Spent: {purchase_amount:.2f} SOL"
    print(f"OLD: {message_old}")

if __name__ == "__main__":
    test_sol_formatting()