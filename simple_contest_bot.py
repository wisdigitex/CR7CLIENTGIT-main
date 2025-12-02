#!/usr/bin/env python3
"""
Simple contest command responder using basic HTTP requests
This avoids all the async/event loop complexity
"""

import json
import time
import requests
from real_monitoring_bot import RealMonitoringBot

class SimpleContestBot:
    def __init__(self):
        # Load config
        with open('config.json', 'r') as f:
            self.config = json.load(f)
        
        self.bot_token = self.config["TELEGRAM_BOT_TOKEN"]
        self.last_update_id = 0
        
    def get_contest_message(self):
        """Generate contest progress message"""
        try:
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
            message = f"🏆 Contest Progress\n"
            message += f"• Total Spent: {progress['total_spent']:.1f} / {progress['target']:.1f} SOL\n"
            message += f"• {progress_bar} {progress_percentage:.0f}%\n\n"
            
            # Add contest countdown
            if countdown["ended"]:
                message += f"⏳ Contest Ended"
            else:
                message += f"⏳ Contest Ends In : {countdown['days']}d {countdown['hours']}h {countdown['minutes']}m {countdown['seconds']}s"
            
            return message
            
        except Exception as e:
            print(f"❌ Failed to generate contest message: {e}")
            return "Sorry, there was an error getting contest information."
    
    def send_message(self, chat_id, text):
        """Send message via Telegram Bot API"""
        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            
            payload = {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML"
            }
            
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                print("✅ Contest response sent successfully")
                return True
            else:
                print(f"❌ Failed to send response: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Failed to send Telegram message: {e}")
            return False
    
    def get_updates(self):
        """Get updates from Telegram"""
        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/getUpdates"
            params = {
                "offset": self.last_update_id + 1,
                "timeout": 5
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if data["ok"] and data["result"]:
                    return data["result"]
            
            return []
            
        except Exception as e:
            print(f"❌ Failed to get updates: {e}")
            return []
    
    def handle_updates(self, updates):
        """Process incoming updates"""
        for update in updates:
            try:
                self.last_update_id = update["update_id"]
                
                # Check for message with /contest command
                if "message" in update:
                    message = update["message"]
                    text = message.get("text", "").strip()
                    
                    if text == "/contest":
                        chat_id = message["chat"]["id"]
                        user_id = message["from"]["id"]
                        username = message["from"].get("username", "Unknown")
                        
                        print(f"🏆 Contest command from @{username} (ID: {user_id}) in chat {chat_id}")
                        
                        # Generate and send contest message
                        contest_message = self.get_contest_message()
                        self.send_message(chat_id, contest_message)
                        
            except Exception as e:
                print(f"❌ Failed to handle update: {e}")
    
    def run(self):
        """Main polling loop"""
        print("🚀 Starting Simple Contest Bot...")
        print("Listening for /contest commands...")
        
        while True:
            try:
                # Get updates from Telegram
                updates = self.get_updates()
                
                if updates:
                    self.handle_updates(updates)
                
                # Small delay between polls
                time.sleep(1)
                
            except KeyboardInterrupt:
                print("\\n🛑 Contest bot stopped by user")
                break
            except Exception as e:
                print(f"❌ Polling error: {e}")
                time.sleep(5)  # Wait longer on error

def main():
    """Main entry point"""
    bot = SimpleContestBot()
    bot.run()

if __name__ == "__main__":
    main()