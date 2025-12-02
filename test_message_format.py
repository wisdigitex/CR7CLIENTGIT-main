#!/usr/bin/env python3
"""
Test the contest message formatting
"""

from simple_contest_bot import SimpleContestBot

def test_message_format():
    """Test that the contest message has proper line breaks"""
    bot = SimpleContestBot()
    message = bot.get_contest_message()
    
    print("📤 Generated contest message:")
    print("=" * 50)
    print(message)
    print("=" * 50)
    
    # Check for proper newlines
    if "\\n" in message:
        print("❌ ERROR: Message contains escaped newlines (\\n)")
    else:
        print("✅ SUCCESS: Message has proper line breaks")
    
    # Count actual line breaks
    lines = message.split('\n')
    print(f"📊 Message has {len(lines)} lines")
    
    for i, line in enumerate(lines, 1):
        print(f"   Line {i}: {repr(line)}")

if __name__ == "__main__":
    test_message_format()