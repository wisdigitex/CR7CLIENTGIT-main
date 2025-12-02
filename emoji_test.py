#!/usr/bin/env python3
"""
Test the dynamic emoji calculation for purchase messages
"""

def calculate_emojis(amount_sol):
    """Calculate number of emojis based on SOL amount (1 emoji per 0.10 SOL)"""
    emoji_count = max(1, int(amount_sol / 0.10))  # At least 1 emoji, 1 per 0.10 SOL
    return emoji_count

def create_emoji_string(emoji_count):
    """Create the emoji string for Telegram"""
    return "<tg-emoji emoji-id='5897893002612841113'>⚽</tg-emoji>" * emoji_count

# Test different SOL amounts
test_amounts = [0.05, 0.1, 0.2, 0.5, 1.0, 1.5, 2.0, 5.0, 10.0]

print("🎯 Dynamic Emoji Calculation Test")
print("=" * 50)
print("Formula: 1 emoji per 0.10 SOL (minimum 1 emoji)")
print()

for amount in test_amounts:
    emoji_count = calculate_emojis(amount)
    emoji_string = create_emoji_string(emoji_count)
    
    print(f"💰 {amount:5.2f} SOL → {emoji_count:2d} emoji{'s' if emoji_count != 1 else ''}")
    print(f"   {emoji_string}")
    print()

print("✅ Test completed! The bot will now show dynamic emojis based on purchase amount.")