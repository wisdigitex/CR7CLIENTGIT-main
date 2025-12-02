#!/usr/bin/env python3
"""
Simple webhook server for handling Telegram /contest commands
This runs as a separate web service to avoid event loop conflicts
"""

import json
import asyncio
from datetime import datetime
from aiohttp import web, ClientSession
from real_monitoring_bot import RealMonitoringBot

class ContestWebhookServer:
    def __init__(self):
        # Load config for bot token and webhook settings
        with open('config.json', 'r') as f:
            self.config = json.load(f)
        
        self.bot_token = self.config["TELEGRAM_BOT_TOKEN"]
        self.webhook_port = self.config.get("WEBHOOK_PORT", 5000)
        
    async def handle_webhook(self, request):
        """Handle incoming webhook from Telegram"""
        try:
            data = await request.json()
            print(f"📩 Received webhook: {json.dumps(data, indent=2)}")
            
            # Check if this is a message update
            if "message" in data:
                message = data["message"]
                if message.get("text", "").strip() == "/contest":
                    # Handle contest command
                    await self.handle_contest_command(message)
            
            return web.Response(text="OK")
            
        except Exception as e:
            print(f"❌ Webhook error: {e}")
            return web.Response(text="Error", status=500)
    
    async def handle_contest_command(self, message):
        """Handle /contest command"""
        try:
            chat_id = message["chat"]["id"]
            user_id = message["from"]["id"]
            
            print(f"🏆 Contest command from user {user_id} in chat {chat_id}")
            
            # Create monitoring bot instance to get contest data
            monitoring_bot = RealMonitoringBot()
            
            # Get contest progress and countdown
            progress = monitoring_bot.get_contest_progress()
            countdown = monitoring_bot.get_contest_countdown()
            
            # Calculate progress percentage
            progress_percentage = min((progress['total_spent'] / progress['target']) * 100, 100.0)
            
            # Create progress bar with yellow filled and white empty
            filled_blocks = int((progress_percentage / 100) * 10)
            empty_blocks = 10 - filled_blocks
            progress_bar = "🟨" * filled_blocks + "◻️" * empty_blocks
            
            # Create contest progress message
            response_message = f"🏆 Contest Progress\\n"
            response_message += f"• Total Spent: {progress['total_spent']:.1f} / {progress['target']:.1f} SOL\\n"
            response_message += f"• {progress_bar} {progress_percentage:.0f}%\\n\\n"
            
            # Add contest countdown
            if countdown["ended"]:
                response_message += f"⏳ Contest Ended"
            else:
                response_message += f"⏳ Contest Ends In : {countdown['days']}d {countdown['hours']}h {countdown['minutes']}m {countdown['seconds']}s"
            
            # Send response via Telegram API
            await self.send_telegram_message(chat_id, response_message)
            
        except Exception as e:
            print(f"❌ Failed to handle contest command: {e}")
    
    async def send_telegram_message(self, chat_id, text):
        """Send message via Telegram Bot API"""
        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            
            payload = {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML"
            }
            
            async with ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status == 200:
                        print("✅ Contest response sent successfully")
                    else:
                        print(f"❌ Failed to send response: {response.status}")
                        
        except Exception as e:
            print(f"❌ Failed to send Telegram message: {e}")
    
    async def setup_webhook(self):
        """Setup webhook with Telegram"""
        try:
            # For now, we'll use polling instead of webhook to avoid setup complexity
            print("ℹ️ Using polling mode (webhook setup skipped)")
            
        except Exception as e:
            print(f"❌ Failed to setup webhook: {e}")
    
    async def start_polling(self):
        """Simple polling to check for messages"""
        print("🔄 Starting simple polling for /contest commands...")
        last_update_id = 0
        
        while True:
            try:
                # Get updates from Telegram
                url = f"https://api.telegram.org/bot{self.bot_token}/getUpdates"
                params = {"offset": last_update_id + 1, "timeout": 10}
                
                async with ClientSession() as session:
                    async with session.get(url, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            if data["ok"] and data["result"]:
                                for update in data["result"]:
                                    last_update_id = update["update_id"]
                                    
                                    # Check for /contest command
                                    if "message" in update:
                                        message = update["message"]
                                        if message.get("text", "").strip() == "/contest":
                                            await self.handle_contest_command(message)
                            
                await asyncio.sleep(1)  # Small delay between polls
                
            except Exception as e:
                print(f"❌ Polling error: {e}")
                await asyncio.sleep(5)  # Wait longer on error
    
    async def start_server(self):
        """Start the webhook server"""
        try:
            app = web.Application()
            app.router.add_post('/webhook', self.handle_webhook)
            app.router.add_get('/', lambda req: web.Response(text="Contest Bot Webhook Active"))
            
            # Start polling instead of webhook server for simplicity
            await self.start_polling()
            
        except Exception as e:
            print(f"❌ Server error: {e}")

async def main():
    """Main entry point"""
    server = ContestWebhookServer()
    await server.start_server()

if __name__ == "__main__":
    print("🚀 Starting Contest Webhook Server...")
    print("This will handle /contest commands via polling")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\\n🛑 Contest webhook server stopped by user")
    except Exception as e:
        print(f"❌ Contest webhook server failed: {e}")