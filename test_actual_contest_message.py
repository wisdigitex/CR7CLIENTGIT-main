#!/usr/bin/env python3
"""
Test the actual contest message generation to verify SOL formatting
"""

import asyncio
from real_monitoring_bot import RealMonitoringBot

async def test_contest_message():
    """Test the actual contest message with 1 decimal formatting"""
    print("🔍 Testing actual contest message generation...")
    
    try:
        # Create bot instance
        bot = RealMonitoringBot()
        
        # Get the contest message (this uses our updated formatting)
        contest_message = bot.get_contest_message()
        
        print("\n📋 Generated Contest Message:")
        print("=" * 50)
        print(contest_message)
        print("=" * 50)
        
        # Also test the contest progress data directly
        progress = bot.get_contest_progress()
        print(f"\n📊 Raw Progress Data:")
        print(f"   Total spent: {progress['total_spent']:.1f} SOL")
        print(f"   Target: {progress['target']:.1f} SOL")
        print(f"   Percentage: {progress['percentage']:.2f}%")
        
        print("\n✅ Contest message test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_contest_message())