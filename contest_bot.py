#!/usr/bin/env python3
"""
Simple Telegram bot for contest commands that runs separately from the main monitoring bot
This avoids event loop conflicts by running in its own process
"""

import asyncio
import json
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from real_monitoring_bot import RealMonitoringBot

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class ContestBot:
    def __init__(self):
        # Load config for bot token
        with open('config.json', 'r') as f:
            self.config = json.load(f)
        
        self.bot_token = self.config["TELEGRAM_BOT_TOKEN"]
        self.group_id = self.config["TELEGRAM_GROUP_ID"]
        
        # Create application
        self.app = Application.builder().token(self.bot_token).build()
        
        # Add command handlers
        self.app.add_handler(CommandHandler("contest", self.handle_contest))
        
    async def handle_contest(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /contest command"""
        try:
            logger.info(f"Contest command received from user {update.effective_user.id}")
            
            # Create a temporary bot instance to get contest data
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
            
            # Send the message
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=message,
                parse_mode='HTML'
            )
            
            logger.info(f"Contest command response sent successfully")
            
        except Exception as e:
            logger.error(f"Failed to handle contest command: {e}")
            try:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="Sorry, there was an error getting contest information.",
                    parse_mode='HTML'
                )
            except:
                pass

    async def start(self):
        """Start the contest bot"""
        try:
            logger.info("🤖 Starting Contest Command Bot...")
            await self.app.run_polling(drop_pending_updates=True)
        except Exception as e:
            logger.error(f"Contest bot error: {e}")

async def main():
    """Main entry point"""
    contest_bot = ContestBot()
    await contest_bot.start()

if __name__ == "__main__":
    print("🚀 Starting Contest Command Bot...")
    print("This bot handles /contest commands independently")
    print("Run this alongside the main monitoring bot")
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Contest bot stopped by user")
    except Exception as e:
        print(f"❌ Contest bot failed: {e}")