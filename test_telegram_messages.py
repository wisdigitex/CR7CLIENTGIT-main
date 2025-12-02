#!/usr/bin/env python3
"""
Test script to verify Telegram messaging is working correctly
"""

import asyncio
import json
import logging
from telegram import Bot
from telegram.error import TelegramError

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_telegram_connection():
    """Test basic Telegram bot connection"""
    try:
        # Load config
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        bot_token = config.get('TELEGRAM_BOT_TOKEN')
        if not bot_token:
            print("❌ No bot token found in config.json")
            return False
        
        # Create bot instance
        bot = Bot(token=bot_token)
        
        # Test basic connection
        print("🔍 Testing Telegram bot connection...")
        me = await bot.get_me()
        print(f"✅ Bot connected successfully: @{me.username}")
        
        return True
        
    except Exception as e:
        print(f"❌ Telegram connection failed: {e}")
        return False

async def test_send_message():
    """Test sending a message to the configured group"""
    try:
        # Load config
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        bot_token = config.get('TELEGRAM_BOT_TOKEN')
        use_private = config.get('USE_PRIVATE_GROUP', False)
        
        if use_private:
            chat_id = config.get('TELEGRAM_PRIVATE_GROUP_ID')
            group_name = "private group"
        else:
            chat_id = config.get('TELEGRAM_GROUP_ID')
            group_name = "main group"
        
        if not chat_id:
            print(f"❌ No {group_name} ID found in config.json")
            return False
        
        # Create bot instance
        bot = Bot(token=bot_token)
        
        # Test message
        test_message = "🧪 <b>Telegram Test Message</b>\n\nThis is a test to verify the bot can send messages successfully.\n\n✅ If you see this, Telegram messaging is working!"
        
        print(f"📤 Sending test message to {group_name} ({chat_id})...")
        
        # Send with timeout
        await asyncio.wait_for(
            bot.send_message(
                chat_id=chat_id,
                text=test_message,
                parse_mode='HTML'
            ),
            timeout=30
        )
        
        print(f"✅ Test message sent successfully to {group_name}!")
        return True
        
    except asyncio.TimeoutError:
        print("❌ Message sending timed out")
        return False
    except TelegramError as e:
        print(f"❌ Telegram error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error sending message: {e}")
        return False

async def test_send_photo():
    """Test sending a photo with caption"""
    try:
        # Load config
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        bot_token = config.get('TELEGRAM_BOT_TOKEN')
        use_private = config.get('USE_PRIVATE_GROUP', False)
        image_url = config.get('CR7_IMAGE_URL')
        
        if not image_url:
            print("⚠️ No image URL found in config, skipping photo test")
            return True
        
        if use_private:
            chat_id = config.get('TELEGRAM_PRIVATE_GROUP_ID')
            group_name = "private group"
        else:
            chat_id = config.get('TELEGRAM_GROUP_ID')
            group_name = "main group"
        
        if not chat_id:
            print(f"❌ No {group_name} ID found in config.json")
            return False
        
        # Create bot instance
        bot = Bot(token=bot_token)
        
        # Test message
        test_message = "🖼️ <b>Photo Test</b>\n\nTesting image sending with caption..."
        
        print(f"📤 Sending test photo to {group_name}...")
        
        # Send with timeout
        await asyncio.wait_for(
            bot.send_photo(
                chat_id=chat_id,
                photo=image_url,
                caption=test_message,
                parse_mode='HTML'
            ),
            timeout=30
        )
        
        print(f"✅ Test photo sent successfully to {group_name}!")
        return True
        
    except asyncio.TimeoutError:
        print("❌ Photo sending timed out")
        return False
    except TelegramError as e:
        print(f"❌ Telegram error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error sending photo: {e}")
        return False

async def main():
    """Run all tests"""
    print("🤖 Telegram Messaging Test")
    print("=" * 50)
    
    # Test 1: Basic connection
    connection_ok = await test_telegram_connection()
    if not connection_ok:
        print("\n❌ Connection test failed. Check your bot token.")
        return
    
    # Test 2: Send message
    print("\n" + "=" * 50)
    message_ok = await test_send_message()
    
    # Test 3: Send photo
    print("\n" + "=" * 50)
    photo_ok = await test_send_photo()
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 TEST SUMMARY:")
    print(f"Connection: {'✅ PASS' if connection_ok else '❌ FAIL'}")
    print(f"Message: {'✅ PASS' if message_ok else '❌ FAIL'}")
    print(f"Photo: {'✅ PASS' if photo_ok else '❌ FAIL'}")
    
    if connection_ok and message_ok:
        print("\n🎉 Telegram messaging is working correctly!")
        print("💡 Your bot should now be able to send messages without timeouts.")
    else:
        print("\n⚠️ Some tests failed. Check the issues above.")

if __name__ == "__main__":
    asyncio.run(main())

