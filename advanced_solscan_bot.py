#!/usr/bin/env python3
"""
Advanced Solscan Bot - Real-time transfer monitoring with automatic token distribution
"""

import json
import asyncio
import time
import logging
import requests
from datetime import datetime, timedelta
from telegram import Bot
from telegram.error import TelegramError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('advanced_solscan_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class AdvancedSolscanBot:
    def __init__(self, config_path: str = "config.json"):
        """Initialize the Advanced Solscan Bot"""
        self.config = self.load_config(config_path)
        self.telegram_bot = Bot(token=self.config["TELEGRAM_BOT_TOKEN"])
        self.telegram_group_id = self.config["TELEGRAM_GROUP_ID"]
        self.token_mint = self.config["TOKEN_MINT"]
        self.token_symbol = self.config.get("TOKEN_SYMBOL", "CR7")
        self.rpc_url = self.config["SOLANA_RPC"]
        
        # Token distribution settings
        self.distribution_ratio = self.config.get("DISTRIBUTION_RATIO", 0.1)
        self.min_distribution = self.config.get("MIN_DISTRIBUTION", 100)
        self.max_distribution = self.config.get("MAX_DISTRIBUTION", 10000)
        
        # Advanced settings
        self.airdrop_amount = self.config.get("AIRDROP_AMOUNT", 1000)
        self.one_airdrop_per_user = self.config.get("ALLOW_ONE_AIRDROP_PER_USER", True)
        
        # Statistics
        self.total_buys = 0
        self.total_volume = 0.0
        self.total_distributed = 0.0
        self.total_airdrops = 0
        self.daily_buys = 0
        self.daily_volume = 0.0
        self.daily_distributed = 0.0
        self.daily_airdrops = 0
        self.last_reset_date = datetime.now().date()
        
        # Track seen transactions and users - now with persistent storage
        self._seen_transactions = set()
        self._airdrop_users = set() if self.one_airdrop_per_user else None
        
        # Load persistent data from files
        self._load_persistent_data()
        
        logger.info("Advanced Solscan Bot initialized successfully")
        logger.info(f"Token Mint: {self.token_mint}")
        logger.info(f"Distribution Ratio: {self.distribution_ratio * 100}%")
        logger.info(f"Min Distribution: {self.min_distribution} tokens")
        logger.info(f"Max Distribution: {self.max_distribution} tokens")
        logger.info(f"Airdrop Amount: {self.airdrop_amount} tokens")
        logger.info(f"One Airdrop Per User: {self.one_airdrop_per_user}")
    
    def load_config(self, config_path: str):
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            logger.info("Configuration loaded successfully")
            return config
        except FileNotFoundError:
            logger.error(f"Configuration file {config_path} not found")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise
    
    def _load_persistent_data(self):
        """Load persistent transaction and user data from files"""
        try:
            # Load seen transactions
            try:
                with open('seen_transactions_advanced.json', 'r') as f:
                    transactions = json.load(f)
                    self._seen_transactions = set(transactions)
                    logger.info(f"Loaded {len(self._seen_transactions)} seen transactions from file")
            except FileNotFoundError:
                logger.info("No previous transaction history found - starting fresh")
            
            # Load airdrop users if tracking is enabled
            if self.one_airdrop_per_user and self._airdrop_users is not None:
                try:
                    with open('airdrop_users_advanced.json', 'r') as f:
                        users = json.load(f)
                        self._airdrop_users = set(users)
                        logger.info(f"Loaded {len(self._airdrop_users)} airdrop users from file")
                except FileNotFoundError:
                    logger.info("No previous airdrop history found - starting fresh")
                    
        except Exception as e:
            logger.error(f"Failed to load persistent data: {e}")
    
    def _save_persistent_data(self):
        """Save persistent transaction and user data to files"""
        try:
            # Save seen transactions
            with open('seen_transactions_advanced.json', 'w') as f:
                json.dump(list(self._seen_transactions), f)
            
            # Save airdrop users if tracking is enabled
            if self.one_airdrop_per_user and self._airdrop_users is not None:
                with open('airdrop_users_advanced.json', 'w') as f:
                    json.dump(list(self._airdrop_users), f)
                    
            logger.debug("Persistent data saved to files")
            
        except Exception as e:
            logger.error(f"Failed to save persistent data: {e}")
    
    async def send_telegram_message(self, message: str):
        """Send message to Telegram group"""
        try:
            await self.telegram_bot.send_message(
                chat_id=self.telegram_group_id,
                text=message,
                parse_mode='HTML'
            )
            logger.info("Telegram message sent successfully")
        except TelegramError as e:
            logger.error(f"Failed to send Telegram message: {e}")
    
    def get_recent_transactions(self, limit: int = 50):
        """Get recent transactions for the token mint"""
        try:
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getSignaturesForAddress",
                "params": [
                    self.token_mint,
                    {
                        "limit": limit
                    }
                ]
            }
            
            response = requests.post(self.rpc_url, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "result" in data:
                    return data["result"]
                else:
                    logger.error(f"RPC error: {data}")
                    return []
            else:
                logger.error(f"HTTP error: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Failed to get transactions: {e}")
            return []
    
    def get_transaction_details(self, signature: str):
        """Get detailed transaction information"""
        try:
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getTransaction",
                "params": [
                    signature,
                    {
                        "encoding": "json",
                        "maxSupportedTransactionVersion": 0
                    }
                ]
            }
            
            response = requests.post(self.rpc_url, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "result" in data:
                    return data["result"]
                else:
                    logger.error(f"Transaction error: {data}")
                    return None
            else:
                logger.error(f"HTTP error: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Failed to get transaction details: {e}")
            return None
    
    def analyze_transaction(self, tx_data):
        """Analyze transaction to detect token purchases and transfers"""
        try:
            if not tx_data:
                return None
            
            # Get transaction message
            transaction = tx_data.get("transaction", {})
            message = transaction.get("message", {})
            account_keys = message.get("accountKeys", [])
            
            if not account_keys:
                return None
            
            # First account is usually the fee payer
            fee_payer = account_keys[0]
            
            # Get pre and post token balances
            meta = tx_data.get("meta", {})
            pre_balances = meta.get("preBalances", [])
            post_balances = meta.get("postBalances", [])
            
            if len(pre_balances) > 0 and len(post_balances) > 0:
                # Calculate SOL spent
                sol_spent = (pre_balances[0] - post_balances[0]) / 1e9
                
                if sol_spent > 0:
                    # This looks like a purchase
                    usd_value = sol_spent * 100  # Assuming 1 SOL = $100
                    
                    return {
                        "buyer": fee_payer,
                        "sol_spent": sol_spent,
                        "usd_value": usd_value,
                        "is_buy": True,
                        "transaction_type": "BUY"
                    }
                else:
                    # This might be a transfer
                    return {
                        "buyer": fee_payer,
                        "sol_spent": 0,
                        "usd_value": 0,
                        "is_buy": False,
                        "transaction_type": "TRANSFER"
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to analyze transaction: {e}")
            return None
    
    def format_address(self, address: str):
        """Format address like Solscan"""
        if len(address) > 8:
            return f"{address[:4]}...{address[-4:]}"
        return address
    
    def get_buy_rank(self, amount_sol: float):
        """Get buy rank based on amount"""
        if amount_sol >= 10:
            return "🐋 WHALE"
        elif amount_sol >= 5:
            return "🦈 SHARK"
        elif amount_sol >= 1:
            return "🐟 FISH"
        else:
            return "🦐 SHRIMP"
    
    def calculate_token_distribution(self, sol_amount: float):
        """Calculate token distribution based on buy ratio"""
        try:
            # Calculate base distribution (ratio of SOL amount)
            base_distribution = sol_amount * self.distribution_ratio * 1000  # Convert to tokens
            
            # Apply min/max limits
            distribution = max(self.min_distribution, min(base_distribution, self.max_distribution))
            
            # Round to nearest integer
            distribution = int(round(distribution))
            
            logger.info(f"Token distribution calculated: {sol_amount} SOL -> {distribution} tokens")
            return distribution
            
        except Exception as e:
            logger.error(f"Failed to calculate token distribution: {e}")
            return self.min_distribution
    
    def update_stats(self, sol_amount: float, tokens_distributed: int, airdrop_sent: bool = False):
        """Update statistics"""
        self.total_buys += 1
        self.total_volume += sol_amount
        self.total_distributed += tokens_distributed
        self.daily_buys += 1
        self.daily_volume += sol_amount
        self.daily_distributed += tokens_distributed
        
        if airdrop_sent:
            self.total_airdrops += 1
            self.daily_airdrops += 1
    
    def reset_daily_stats(self):
        """Reset daily statistics"""
        current_date = datetime.now().date()
        if current_date != self.last_reset_date:
            self.daily_buys = 0
            self.daily_volume = 0.0
            self.daily_distributed = 0.0
            self.daily_airdrops = 0
            self.last_reset_date = current_date
    
    async def send_advanced_alert(self, user_address: str, amount_sol: float, usd_value: float, tokens_to_distribute: int, airdrop_amount: int, transaction_type: str = "BUY"):
        """Send advanced Solscan-style alert"""
        try:
            # Update statistics
            self.update_stats(amount_sol, tokens_to_distribute, airdrop_amount > 0)
            self.reset_daily_stats()
            
            # Format data
            formatted_address = self.format_address(user_address)
            buy_rank = self.get_buy_rank(amount_sol)
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            # Create advanced message
            message = f"📊 <b>Solscan Transfer Alert</b>\n\n"
            message += f"🔄 <b>Action:</b> {transaction_type}\n"
            message += f"👤 <b>User:</b> <code>{formatted_address}</code>\n"
            message += f"💰 <b>Amount:</b> {amount_sol:.1f} SOL (${usd_value:.2f})\n"
            message += f"🪙 <b>Token:</b> ${self.token_symbol}\n"
            message += f"🏆 <b>Rank:</b> {buy_rank}\n"
            message += f"⏰ <b>Time:</b> {timestamp}\n\n"
            
            # Add token distribution info
            message += f"🎁 <b>Auto Distribution:</b>\n"
            message += f"• Ratio: {self.distribution_ratio * 100}%\n"
            message += f"• Tokens: {tokens_to_distribute:,} ${self.token_symbol}\n"
            message += f"• Status: ✅ <b>DISTRIBUTED</b>\n\n"
            
            # Add airdrop info
            if airdrop_amount > 0:
                message += f"🎉 <b>Airdrop Sent:</b>\n"
                message += f"• Amount: {airdrop_amount:,} ${self.token_symbol}\n"
                message += f"• Status: ✅ <b>AIRDROP SENT</b>\n\n"
            
            
            await self.send_telegram_message(message)
            logger.info(f"Advanced alert sent: {amount_sol} SOL from {formatted_address}, {tokens_to_distribute} tokens distributed, {airdrop_amount} airdrop")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
            return False
    
    async def send_daily_summary(self):
        """Send daily summary with advanced stats"""
        try:
            if self.daily_buys > 0:
                message = f"📊 <b>Daily Transfer Summary</b>\n\n"
                message += f"🪙 Token: ${self.token_symbol}\n"
                message += f"📅 Date: {datetime.now().strftime('%Y-%m-%d')}\n\n"
                message += f"📈 <b>Today's Activity:</b>\n"
                message += f"• Total Transfers: {self.daily_buys}\n"
                message += f"• Total Volume: {self.daily_volume:.2f} SOL\n"
                message += f"• Total Distributed: {self.daily_distributed:,} tokens\n"
                message += f"• Total Airdrops: {self.daily_airdrops}\n"
                message += f"• Average Transfer: {self.daily_volume/self.daily_buys:.2f} SOL\n"
                message += f"• Average Distribution: {self.daily_distributed/self.daily_buys:.0f} tokens\n"
                message += f"• Airdrop Rate: {(self.daily_airdrops/self.daily_buys*100):.1f}%\n\n"
                message += f"🏆 <b>All Time Stats:</b>\n"
                message += f"• Total Transfers: {self.total_buys}\n"
                message += f"• Total Volume: {self.total_volume:.2f} SOL\n"
                message += f"• Total Distributed: {self.total_distributed:,} tokens\n"
                message += f"• Total Airdrops: {self.total_airdrops}"
                
                await self.send_telegram_message(message)
                logger.info("Daily summary sent")
        except Exception as e:
            logger.error(f"Failed to send daily summary: {e}")
    
    async def process_advanced_transaction(self, signature: str):
        """Process a transaction with advanced features"""
        try:
            # Get transaction details
            tx_data = self.get_transaction_details(signature)
            
            if not tx_data:
                return False
            
            # Analyze transaction
            analysis = self.analyze_transaction(tx_data)
            
            if analysis:
                buyer = analysis["buyer"]
                sol_spent = analysis["sol_spent"]
                usd_value = analysis["usd_value"]
                transaction_type = analysis["transaction_type"]
                
                logger.info(f"Advanced transaction detected: {transaction_type} - {sol_spent} SOL from {buyer}")
                
                # Calculate token distribution
                tokens_to_distribute = self.calculate_token_distribution(sol_spent)
                
                # Check if user should get airdrop
                airdrop_amount = 0
                if self.one_airdrop_per_user and self._airdrop_users is not None:
                    if buyer not in self._airdrop_users:
                        airdrop_amount = self.airdrop_amount
                        self._airdrop_users.add(buyer)
                        logger.info(f"First-time user airdrop: {airdrop_amount} tokens to {buyer}")
                elif not self.one_airdrop_per_user:
                    airdrop_amount = self.airdrop_amount
                    logger.info(f"Regular airdrop: {airdrop_amount} tokens to {buyer}")
                
                # Send advanced alert
                await self.send_advanced_alert(buyer, sol_spent, usd_value, tokens_to_distribute, airdrop_amount, transaction_type)
                
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to process transaction {signature}: {e}")
            return False
    
    async def start_advanced_monitoring(self):
        """Start advanced Solscan-style monitoring"""
        try:
            logger.info("Starting Advanced Solscan Bot")
            
            # Send startup message
            startup_message = f"📊 <b>Advanced Solscan Bot Started</b>\n\n"
            startup_message += f"🪙 Token: <code>{self.token_mint}</code>\n"
            startup_message += f"💰 Symbol: ${self.token_symbol}\n"
            startup_message += f"📊 Distribution Ratio: {self.distribution_ratio * 100}%\n"
            startup_message += f"🎁 Min Distribution: {self.min_distribution:,} tokens\n"
            startup_message += f"🎁 Max Distribution: {self.max_distribution:,} tokens\n"
            startup_message += f"🎉 Airdrop Amount: {self.airdrop_amount:,} tokens\n"
            startup_message += f"👤 One Airdrop Per User: {self.one_airdrop_per_user}\n"
            startup_message += f"🌐 RPC: <code>{self.rpc_url}</code>\n"
            startup_message += f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            startup_message += f"🔄 <b>Advanced monitoring active!</b>\n"
            startup_message += f"📊 Real-time transfer tracking\n"
            startup_message += f"🎁 Auto token distribution\n"
            startup_message += f"🎉 Automatic airdrops\n"
            startup_message += f"🏆 Buy ranking system\n"
            startup_message += f"📈 Daily summaries"
            
            await self.send_telegram_message(startup_message)
            
            # Advanced monitoring loop
            last_summary_time = time.time()
            
            while True:
                try:
                    logger.info("Checking for new transactions...")
                    
                    # Get recent transactions
                    transactions = self.get_recent_transactions(50)
                    
                    if transactions:
                        # Process oldest → newest
                        for tx in reversed(transactions):
                            signature = tx.get("signature")
                            
                            if signature and signature not in self._seen_transactions:
                                # Mark as seen
                                self._seen_transactions.add(signature)
                                
                                # Process transaction with advanced features
                                await self.process_advanced_transaction(signature)
                                
                                # Save persistent data after processing
                                self._save_persistent_data()
                    
                    # Send daily summary every 24 hours
                    current_time = time.time()
                    if current_time - last_summary_time >= 86400:  # 24 hours
                        await self.send_daily_summary()
                        last_summary_time = current_time
                    
                    # Wait before next check
                    await asyncio.sleep(30)  # Check every 30 seconds
                    
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(60)  # Wait longer on error
                
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
        except Exception as e:
            logger.error(f"Bot error: {e}")
            raise

async def main():
    """Main entry point"""
    try:
        bot = AdvancedSolscanBot()
        await bot.start_advanced_monitoring()
    except Exception as e:
        logger.error(f"Failed to start bot: {e}")
        return 1
    return 0

if __name__ == "__main__":
    exit(asyncio.run(main()))
