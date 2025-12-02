#!/usr/bin/env python3
"""
Test script to verify the contest command functionality works
This will create a bot instance and manually test the contest progress message
"""

import asyncio
import json
from real_monitoring_bot import RealMonitoringBot

async def test_contest_command():
    """Test the contest command functionality"""
    try:
        print("🔍 Testing contest command functionality...")
        
        # Create bot instance
        bot = RealMonitoringBot()
        
        # Test contest progress calculation
        print("\n📊 Testing contest progress calculation...")
        progress = bot.get_contest_progress()
        print(f"   Total spent: {progress['total_spent']:.6f} SOL")
        print(f"   Target: {progress['target']:.1f} SOL") 
        print(f"   Percentage: {progress['percentage']:.2f}%")
        
        # Test contest countdown
        print("\n⏰ Testing contest countdown...")
        countdown = bot.get_contest_countdown()
        print(f"   Contest ended: {countdown.get('ended', False)}")
        if not countdown.get('ended', False):
            print(f"   Time remaining: {countdown.get('days', 0)}d {countdown.get('hours', 0)}h {countdown.get('minutes', 0)}m {countdown.get('seconds', 0)}s")
        
        # Test manual contest message sending
        print("\n📤 Testing manual contest message sending...")
        await bot.send_contest_progress_manually()
        
        print("\n✅ Contest command test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Run the test
    asyncio.run(test_contest_command())