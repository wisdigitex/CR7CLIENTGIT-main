#!/usr/bin/env python3
"""
Real Monitoring Bot - Real-time SOL payment detection with automatic token distribution
Compatible with Railway deployment and persistent storage
"""

import json
import asyncio
import time
import logging
import requests
import os
from datetime import datetime
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.error import TelegramError
# Import Railway utilities for persistent storage
from railway_utils import load_json_file, save_json_file, get_environment_info
# Import PostgreSQL storage (automatic fallback to files)
try:
    from postgresql_storage import (
        save_seen_transactions, load_seen_transactions,
        save_contest_progress, load_contest_progress, 
        save_airdrop_users, load_airdrop_users,
        get_storage_status
    )
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False
# Solana SDK imports (optional - for automatic transfers)
try:
    from solana.rpc.api import Client
    from solana.rpc.types import TxOpts
    from solders.keypair import Keypair
    from solders.pubkey import Pubkey as PublicKey
    from solders.signature import Signature
    from solders.transaction import Transaction
    from solders.instruction import Instruction, AccountMeta
    from solders.message import Message
    from solders.hash import Hash
    import base58
    SOLANA_SDK_AVAILABLE = True
except ImportError as e:
    print(f"❌ Solana SDK import failed: {e}")
    SOLANA_SDK_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('real_monitoring_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RealMonitoringBot:
    def __init__(self, config_path: str = "config.json"):
        """Initialize the Real Monitoring Bot"""
        self.config = self.load_config(config_path)
        self.telegram_bot = Bot(token=self.config["TELEGRAM_BOT_TOKEN"])
        self.telegram_group_id = self.config["TELEGRAM_GROUP_ID"]
        self.telegram_private_group_id = self.config.get("TELEGRAM_PRIVATE_GROUP_ID", "")
        self.use_private_group = self.config.get("USE_PRIVATE_GROUP", False)
        
        # Setup Telegram application for command handling
        self.telegram_app = None
        self._setup_telegram_commands()
        
        self.token_mint = self.config["TOKEN_MINT"]
        self.token_symbol = self.config.get("TOKEN_SYMBOL", "CR7")
        self.rpc_url = self.config["SOLANA_RPC"]
        
        # Admin configuration for token distribution
        self.distribution_ratio = self.config.get("DISTRIBUTION_RATIO", 0.1)
        self.min_distribution = self.config.get("MIN_DISTRIBUTION", 100)
        self.max_distribution = self.config.get("MAX_DISTRIBUTION", 10000)
        self.airdrop_amount = self.config.get("AIRDROP_AMOUNT", 1000)
        self.one_airdrop_per_user = self.config.get("ALLOW_ONE_AIRDROP_PER_USER", True)
        self.buy_button_link = self.config.get("BUY_BUTTON_LINK", "https://raydium.io/swap/")
        
        # New pricing and bonus configuration
        self.token_price_per_sol = self.config.get("TOKEN_PRICE_PER_SOL", 7000)  # 1 SOL = 7000 CR7
        self.bonus_tier_1_sol = self.config.get("BONUS_TIER_1_SOL", 1.0)        # 1+ SOL threshold
        self.bonus_tier_1_percentage = self.config.get("BONUS_TIER_1_PERCENTAGE", 0.10)  # 10% bonus
        self.bonus_tier_2_sol = self.config.get("BONUS_TIER_2_SOL", 5.0)        # 5+ SOL threshold  
        self.bonus_tier_2_percentage = self.config.get("BONUS_TIER_2_PERCENTAGE", 0.35)  # 35% bonus
        self.receiver_wallet = self.config.get("RECEIVER_WALLET_ADDRESS", "")   # Wallet to monitor for SOL
        self.min_payment_sol = self.config.get("MIN_PAYMENT_SOL", 0.2)        # Minimum SOL payment to process (from config)
        
        # Presale configuration
        self.presale_end_date = self.config.get("PRESALE_END_DATE", "2025-09-06 23:59:59")
        self.presale_timezone = self.config.get("PRESALE_TIMEZONE", "UTC")
        
        # Real-time monitoring settings
        self.monitoring_active = True
        self.webhook_mode = self.config.get("WEBHOOK_MODE", False)  # Enable webhook mode
        self.check_interval = self.config.get("CHECK_INTERVAL", 60)  # seconds (increased to avoid rate limiting)
        self.max_transactions_per_check = self.config.get("MAX_TRANSACTIONS_PER_CHECK", 30)  # fetch last 30 transactions only
        self.rate_limit_delay = self.config.get("RATE_LIMIT_DELAY", 2)  # seconds between requests
        
        # Contest command handling
        self.last_update_id = 0  # For Telegram command polling
        
        # QuickNode configuration
        self.quicknode_rpc = self.config.get("QUICKNODE_RPC", "")
        if self.quicknode_rpc and self.webhook_mode:
            logger.info("🚀 Webhook mode enabled with QuickNode RPC")
            self.rpc_url = self.quicknode_rpc  # Use QuickNode for better reliability
        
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
        
        # Solana setup for automatic token transfers
        if SOLANA_SDK_AVAILABLE:
            # Use faster RPC client with optimized settings
            from solana.rpc.api import Client
            self.solana_client = Client(self.rpc_url)
            self.rpc_client = Client(self.rpc_url)
            self.admin_wallet = None
            self.admin_token_account = None
            self._setup_admin_wallet()
        else:
            logger.warning("❌ Solana SDK not available")
            self.solana_client = None
            self.rpc_client = None
            self.admin_wallet = None
            self.admin_token_account = None
        
        # Track seen transactions and users - now with persistent storage
        # Enhanced transaction tracking with detailed status information
        self._seen_transactions_detailed = {}  # Dict to store transaction objects with full details
        self._seen_transactions = set()        # Legacy set for backward compatibility
        self._airdrop_users = set() if self.one_airdrop_per_user else None
        
        # Contest tracking
        self.contest_target_sol = self.config.get("CONTEST_TARGET_SOL", 150.0)
        self.contest_end_date = self.config.get("CONTEST_END_DATE", "2025-09-19 23:59:59")
        self.enable_contest = self.config.get("ENABLE_CONTEST", True)
        
        # Cache for SOL price to reduce API calls
        self._sol_price_cache = None
        self._sol_price_cache_time = 0
        self._sol_price_cache_duration = 300  # 5 minutes cache
        
        # Load persistent data from files
        self._load_persistent_data()
        
        # Log environment information
        env_info = get_environment_info()
        logger.info("Real Monitoring Bot initialized successfully")
        logger.info(f"Platform: {env_info.get('platform', 'Unknown')}")
        logger.info(f"Python Version: {env_info.get('python_version', 'Unknown')}")
        logger.info(f"Working Directory: {env_info.get('working_directory', 'Unknown')}")
        logger.info(f"Token Mint: {self.token_mint}")
        logger.info(f"Monitoring Active: {self.monitoring_active}")
        logger.info(f"Check Interval: {self.check_interval} seconds")
        logger.info(f"Distribution Ratio: {self.distribution_ratio * 100}%")
        logger.info(f"Admin Wallet: {self.admin_wallet.pubkey() if self.admin_wallet else 'Not configured'}")
        logger.info(f"Airdrop Amount: {self.airdrop_amount} tokens")
    
    def add_transaction_record(self, received_signature: str, sol_amount: float, wallet_address: str, status: str, sender_signature: str = None):
        """Add or update a transaction record with full details"""
        # Ensure signatures are unique
        if self.is_signature_duplicate(received_signature, sender_signature):
            logger.warning(f"❌ Duplicate signature detected - skipping transaction: {received_signature[:8]}...")
            return False
        
        transaction_record = {
            "received_signature": received_signature,
            "sol_amount": sol_amount,
            "wallet_address": wallet_address,
            "status": status,  # retry_next_loop, filtered, completed
            "sender_signature": sender_signature,  # Proof of token distribution
            "timestamp": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat()
        }
        
        self._seen_transactions_detailed[received_signature] = transaction_record
        # Also add to seen_transactions for immediate duplicate prevention
        self._seen_transactions.add(received_signature)
        logger.info(f"✅ Transaction record added: {received_signature[:8]}... status={status}")
        return True

    def update_transaction_status(self, received_signature: str, new_status: str, sender_signature: str = None):
        """Update the status of an existing transaction"""
        if received_signature in self._seen_transactions_detailed:
            if sender_signature and self.is_signature_duplicate(None, sender_signature, exclude_tx=received_signature):
                logger.warning(f"❌ Duplicate sender signature detected - cannot update: {sender_signature[:8]}...")
                return False
                
            self._seen_transactions_detailed[received_signature]["status"] = new_status
            self._seen_transactions_detailed[received_signature]["last_updated"] = datetime.now().isoformat()
            
            if sender_signature:
                self._seen_transactions_detailed[received_signature]["sender_signature"] = sender_signature
                
            logger.info(f"✅ Transaction status updated: {received_signature[:8]}... status={new_status}")
            
            # Save the updated status immediately to persistent storage
            self._save_persistent_data()
            
            return True
        else:
            logger.warning(f"❌ Transaction not found for status update: {received_signature[:8]}...")
            return False

    def is_signature_duplicate(self, received_signature: str = None, sender_signature: str = None, exclude_tx: str = None):
        """Check if any signature is already used in other transactions"""
        for tx_sig, tx_data in self._seen_transactions_detailed.items():
            if exclude_tx and tx_sig == exclude_tx:
                continue
                
            # Check for duplicate received signature
            if received_signature and tx_data["received_signature"] == received_signature:
                return True
                
            # Check for duplicate sender signature (if it exists)
            if sender_signature and tx_data.get("sender_signature") == sender_signature:
                return True
                
        return False

    def get_transactions_by_status(self, status: str):
        """Get all transactions with a specific status"""
        return {sig: data for sig, data in self._seen_transactions_detailed.items() if data["status"] == status}

    def get_retry_transactions(self):
        """Get all transactions that need to be retried"""
        return self.get_transactions_by_status("retry_next_loop")

    async def retry_failed_transactions(self):
        """Retry all transactions with status 'retry_next_loop'"""
        retry_transactions = self.get_retry_transactions()
        
        if not retry_transactions:
            logger.debug("No transactions to retry")
            return
        
        logger.info(f"🔄 Retrying {len(retry_transactions)} failed transactions...")
        
        retry_success_count = 0
        retry_failed_count = 0
        
        for signature, tx_data in retry_transactions.items():
            try:
                logger.info(f"🔄 Retrying transaction: {signature[:8]}... ({tx_data['sol_amount']} SOL)")
                
                # Calculate token distribution again
                sol_amount = tx_data["sol_amount"]
                wallet_address = tx_data["wallet_address"]
                
                # Check if user should get airdrop (if not already received)
                airdrop_amount = 0
                should_get_airdrop = False
                if self.one_airdrop_per_user and self._airdrop_users is not None:
                    if wallet_address not in self._airdrop_users:
                        should_get_airdrop = True
                        airdrop_amount = self.airdrop_amount
                        logger.info(f"FIRST-TIME USER AIRDROP (retry): {airdrop_amount} tokens to {wallet_address}")
                elif not self.one_airdrop_per_user:
                    should_get_airdrop = True
                    airdrop_amount = self.airdrop_amount
                    logger.info(f"REGULAR AIRDROP (retry): {airdrop_amount} tokens to {wallet_address}")
                
                # Calculate tokens to distribute
                tokens_to_distribute, bonus_percentage, bonus_tier = self.calculate_token_distribution(sol_amount)
                total_transfer_amount = tokens_to_distribute + airdrop_amount
                
                # Check if we have enough tokens
                current_balance = self.get_admin_token_balance()
                if total_transfer_amount > current_balance:
                    logger.warning(f"❌ Still insufficient tokens for retry {signature[:8]}... - Need {total_transfer_amount:,}, have {current_balance:,}")
                    retry_failed_count += 1
                    continue
                
                # Attempt token transfer
                sender_signature = await self.transfer_tokens_to_buyer(wallet_address, total_transfer_amount)
                
                if sender_signature:
                    logger.info(f"✅ RETRY SUCCESSFUL: {total_transfer_amount} tokens sent to {wallet_address}")
                    logger.info(f"✅ Retry send signature: {sender_signature}")
                    
                    # Update transaction status to completed with sender signature
                    self.update_transaction_status(signature, "completed", sender_signature)
                    
                    # Add user to airdrop list if applicable
                    if should_get_airdrop and self.one_airdrop_per_user and self._airdrop_users is not None:
                        self._airdrop_users.add(wallet_address)
                        logger.info(f"✅ User {wallet_address} added to airdrop users list (retry)")
                    
                    # Send payment alert for successful retry
                    sol_price = self.get_sol_price_usd()
                    usd_value = sol_amount * sol_price
                    await self.send_payment_alert(wallet_address, self.receiver_wallet, sol_amount, usd_value, tokens_to_distribute, airdrop_amount, bonus_tier, signature)
                    
                    retry_success_count += 1
                    
                    # Small delay between successful transfers
                    await asyncio.sleep(0.5)
                else:
                    logger.warning(f"❌ RETRY FAILED: Could not send tokens to {wallet_address}")
                    retry_failed_count += 1
                    # Keep status as retry_next_loop for another attempt later
                
            except Exception as e:
                logger.error(f"Error during retry for {signature[:8]}...: {e}")
                retry_failed_count += 1
                
            # Delay between retry attempts
            await asyncio.sleep(self.rate_limit_delay)
        
        logger.info(f"📊 Retry complete: ✅ {retry_success_count} successful, ❌ {retry_failed_count} failed")
        return retry_success_count > 0

    async def validate_completed_transactions(self):
        """Check completed transactions for missing send signatures and resend tokens if needed"""
        completed_without_proof = self.get_completed_without_proof()
        
        if not completed_without_proof:
            logger.debug("All completed transactions have proof signatures")
            return
        
        logger.info(f"🔍 Found {len(completed_without_proof)} completed transactions without send proof - validating...")
        
        validation_success_count = 0
        validation_failed_count = 0
        
        for signature, tx_data in completed_without_proof.items():
            try:
                logger.info(f"🔍 Validating completed transaction: {signature[:8]}... ({tx_data['sol_amount']} SOL)")
                
                # Calculate token distribution again
                sol_amount = tx_data["sol_amount"]
                wallet_address = tx_data["wallet_address"]
                
                # Check if user should get airdrop (they might have already received it)
                airdrop_amount = 0
                should_get_airdrop = False
                if self.one_airdrop_per_user and self._airdrop_users is not None:
                    if wallet_address not in self._airdrop_users:
                        should_get_airdrop = True
                        airdrop_amount = self.airdrop_amount
                        logger.info(f"FIRST-TIME USER AIRDROP (validation): {airdrop_amount} tokens to {wallet_address}")
                elif not self.one_airdrop_per_user:
                    should_get_airdrop = True
                    airdrop_amount = self.airdrop_amount
                    logger.info(f"REGULAR AIRDROP (validation): {airdrop_amount} tokens to {wallet_address}")
                
                # Calculate tokens to distribute
                tokens_to_distribute, bonus_percentage, bonus_tier = self.calculate_token_distribution(sol_amount)
                total_transfer_amount = tokens_to_distribute + airdrop_amount
                
                # Check if we have enough tokens
                current_balance = self.get_admin_token_balance()
                if total_transfer_amount > current_balance:
                    logger.warning(f"❌ Insufficient tokens for validation resend {signature[:8]}... - Need {total_transfer_amount:,}, have {current_balance:,}")
                    # Change status to retry since we can't complete without proof
                    self.update_transaction_status(signature, "retry_next_loop")
                    validation_failed_count += 1
                    continue
                
                # Resend tokens to ensure user gets them with proof
                logger.info(f"🔄 Resending tokens to ensure proof for transaction: {signature[:8]}...")
                sender_signature = await self.transfer_tokens_to_buyer(wallet_address, total_transfer_amount)
                
                if sender_signature:
                    logger.info(f"✅ VALIDATION RESEND SUCCESSFUL: {total_transfer_amount} tokens sent to {wallet_address}")
                    logger.info(f"✅ Validation send signature: {sender_signature}")
                    
                    # Update transaction with sender signature proof
                    self.update_transaction_status(signature, "completed", sender_signature)
                    
                    # Add user to airdrop list if applicable
                    if should_get_airdrop and self.one_airdrop_per_user and self._airdrop_users is not None:
                        self._airdrop_users.add(wallet_address)
                        logger.info(f"✅ User {wallet_address} added to airdrop users list (validation)")
                    
                    validation_success_count += 1
                    
                    # Small delay between successful transfers
                    await asyncio.sleep(0.5)
                else:
                    logger.warning(f"❌ VALIDATION RESEND FAILED: Could not send tokens to {wallet_address}")
                    # Change status to retry since we couldn't provide proof
                    self.update_transaction_status(signature, "retry_next_loop")
                    validation_failed_count += 1
                
            except Exception as e:
                logger.error(f"Error during validation for {signature[:8]}...: {e}")
                # Change status to retry on error
                self.update_transaction_status(signature, "retry_next_loop")
                validation_failed_count += 1
                
            # Delay between validation attempts
            await asyncio.sleep(self.rate_limit_delay)
        
        logger.info(f"📊 Validation complete: ✅ {validation_success_count} successful, ❌ {validation_failed_count} failed")
        return validation_success_count > 0

    def get_completed_without_proof(self):
        """Get completed transactions that lack sender signature proof"""
        completed_txs = self.get_transactions_by_status("completed")
        return {sig: data for sig, data in completed_txs.items() if not data.get("sender_signature")}

    def _setup_admin_wallet(self):
        """Setup admin wallet for automatic token transfers"""
        try:
            if not SOLANA_SDK_AVAILABLE:
                logger.warning("Solana SDK not available - automatic transfers disabled")
                return
                
            # Get private key from config
            private_key_bytes = self.config.get("WALLET_PRIVATE_KEY")
            if not private_key_bytes:
                logger.warning("No admin wallet private key configured - automatic transfers disabled")
                return
            
            # Convert to Keypair using modern solders API
            self.admin_wallet = Keypair.from_bytes(bytes(private_key_bytes))
            logger.info(f"✅ Admin wallet: {self.admin_wallet.pubkey()}")
            
            # Get admin token account
            self._get_admin_token_account()
            
        except Exception as e:
            logger.error(f"❌ Failed to setup admin wallet: {e}")
            self.admin_wallet = None

    def get_admin_token_balance(self) -> int:
        """Get the current token balance of admin wallet - properly handle decimals with retry logic"""
        max_retries = 3
        retry_delay = 2  # seconds
        
        for attempt in range(max_retries):
            try:
                if not self.admin_token_account:
                    logger.warning("Admin token account not found - cannot check balance")
                    return 0
                    
                # Get token account balance with timeout and retry logic
                response = self.solana_client.get_token_account_balance(self.admin_token_account)
                
                if hasattr(response, 'value') and response.value and hasattr(response.value, 'amount'):
                    # Convert from string to int (tokens are stored as integers with decimals)
                    raw_amount = int(response.value.amount)
                    decimals = getattr(response.value, 'decimals', 9)  # Default to 9 decimals for SPL tokens
                    
                    # Convert to actual token units (divide by 10^decimals)
                    actual_balance = raw_amount // (10 ** decimals)
                    
                    if attempt > 0:
                        logger.info(f"✅ Token balance fetch succeeded on attempt {attempt + 1}")
                    logger.info(f"💰 Admin token balance: {actual_balance:,} tokens (raw: {raw_amount:,}, decimals: {decimals})")
                    return actual_balance
                else:
                    if attempt < max_retries - 1:
                        logger.warning(f"Balance fetch attempt {attempt + 1} failed - retrying in {retry_delay}s...")
                        time.sleep(retry_delay)
                        continue
                    else:
                        logger.warning("Could not fetch admin token balance after all retries")
                        return 0
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Error fetching admin token balance (attempt {attempt + 1}): {e} - retrying...")
                    time.sleep(retry_delay)
                    retry_delay *= 1.5  # Exponential backoff
                else:
                    logger.error(f"Error fetching admin token balance after {max_retries} attempts: {e}")
                    return 0
        
        return 0

    def calculate_required_tokens(self, sol_amount: float, is_first_time_user: bool = False) -> int:
        """Calculate total tokens required for a transaction including airdrop"""
        try:
            # Calculate base tokens
            base_tokens = int(sol_amount * self.token_price_per_sol)
            
            # Calculate bonus tokens
            bonus_tokens = 0
            if sol_amount >= self.bonus_tier_2_sol:
                bonus_tokens = int(base_tokens * self.bonus_tier_2_percentage)
            elif sol_amount >= self.bonus_tier_1_sol:
                bonus_tokens = int(base_tokens * self.bonus_tier_1_percentage)
            
            # Add airdrop if first-time user
            airdrop_tokens = self.airdrop_amount if is_first_time_user else 0
            
            total_required = base_tokens + bonus_tokens + airdrop_tokens
            return total_required
            
        except Exception as e:
            logger.error(f"Error calculating required tokens: {e}")
            return 0

    def get_dynamic_priority_fee(self) -> int:
        """Get fixed priority fee of 0.000042 SOL (42,000 micro-lamports)"""
        fixed_fee = 42_000  # 0.000042 SOL = 42,000 micro-lamports
        logger.info(f"💰 Using fixed priority fee: {fixed_fee} micro-lamports (0.000042 SOL)")
        return fixed_fee

    def get_transaction_details(self, signature: str) -> dict:
        """Get detailed transaction information including sender and SOL amount - with rate limit handling"""
        try:
            # Use manual RPC call which is more reliable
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
            
            response = requests.post(self.rpc_url, json=payload, timeout=15)
            
            if response.status_code != 200:
                return None
                
            data = response.json()
            if not data.get("result"):
                return None
                
            transaction_data = data["result"]
            
            # Extract balance changes to find SOL transfer
            meta = transaction_data.get("meta", {})
            pre_balances = meta.get("preBalances", [])
            post_balances = meta.get("postBalances", [])
            account_keys = transaction_data.get("transaction", {}).get("message", {}).get("accountKeys", [])
            
            # Debug logging
            logger.info(f"🔍 Debug for {signature[:8]}...: Found {len(account_keys)} account keys")
            logger.info(f"🔍 Account keys: {account_keys[:3]}...")  # Show first 3 for debugging
            logger.info(f"🔍 Looking for receiver: {self.config['RECEIVER_WALLET_ADDRESS']}")
            
            if not account_keys or not pre_balances or not post_balances:
                logger.info(f"🔍 Missing data: keys={len(account_keys)}, pre_bal={len(pre_balances)}, post_bal={len(post_balances)}")
                return None
            
            # Find receiver wallet index
            receiver_pubkey_str = self.config['RECEIVER_WALLET_ADDRESS']
            receiver_index = -1
            
            logger.info(f"🔍 Searching for receiver '{receiver_pubkey_str}' in {len(account_keys)} account keys")
            for i, account in enumerate(account_keys):
                logger.info(f"🔍 Checking account {i}: '{account}' (len={len(account)}) vs receiver (len={len(receiver_pubkey_str)})")
                if account == receiver_pubkey_str:
                    logger.info(f"🔍 ✅ Found receiver at index {i}")
                    receiver_index = i
                    break
                else:
                    logger.info(f"🔍 ❌ No match - '{account}' != '{receiver_pubkey_str}'")
            
            if receiver_index == -1:
                logger.info(f"🔍 ❌ Receiver wallet not found in account keys!")
                return None
            
            # Check if receiver wallet received SOL
            if receiver_index < len(pre_balances) and receiver_index < len(post_balances):
                pre_balance = pre_balances[receiver_index] / 1e9  # Convert lamports to SOL
                post_balance = post_balances[receiver_index] / 1e9
                receiver_increase = post_balance - pre_balance
                
                logger.info(f"🔍 Balance check: pre={pre_balance:.9f} SOL, post={post_balance:.9f} SOL, increase={receiver_increase:.9f} SOL")
                
                if receiver_increase <= 0:
                    logger.info(f"🔍 ❌ No SOL increase for receiver (increase={receiver_increase:.9f})")
                    return None
                    
                logger.info(f"🔍 ✅ Receiver got {receiver_increase:.9f} SOL - looking for sender...")
                
                # Find sender (who decreased balance)
                sender = None
                for i, (pre, post) in enumerate(zip(pre_balances, post_balances)):
                    decrease = (pre - post) / 1e9
                    logger.info(f"🔍 Account {i}: {account_keys[i][:8]}... pre={pre/1e9:.9f} post={post/1e9:.9f} decrease={decrease:.9f}")
                    if i != receiver_index and pre > post:
                        if abs(decrease - receiver_increase) < 0.01:  # Account for fees
                            sender = str(account_keys[i])
                            logger.info(f"🔍 ✅ Found sender: {sender[:8]}... (decrease={decrease:.9f} matches increase={receiver_increase:.9f})")
                            break
                        else:
                            logger.info(f"🔍 ❌ Decrease {decrease:.9f} doesn't match increase {receiver_increase:.9f} (diff={abs(decrease - receiver_increase):.9f})")
                
                if not sender:
                    logger.info(f"🔍 ❌ No matching sender found!")
                    return None
                
                return {
                    "sol_amount": receiver_increase,
                    "sender": sender,
                    "receiver": receiver_pubkey_str,
                    "signature": signature
                }
            
            return None
            
        except Exception as e:
            # Check if it's a rate limit error
            if "429" in str(e) or "rate" in str(e).lower():
                logger.warning(f"Rate limited (429) for transaction {signature[:8]}...")
                return None
            else:
                logger.error(f"Error getting transaction details for {signature[:8]}...: {e}")
                return None
    
    def _load_persistent_data(self):
        """Load persistent transaction and user data (file storage first, then PostgreSQL)"""
        try:
            # Always try to load from files first (most reliable)
            transactions_data = load_json_file('seen_transactions.json', [])
            
            # Check if it's new format (dict) or old format (list)
            if isinstance(transactions_data, dict):
                # New format with detailed transaction records
                self._seen_transactions_detailed = transactions_data
                self._seen_transactions = set(transactions_data.keys())
                logger.info(f"Loaded {len(self._seen_transactions_detailed)} detailed transaction records from file storage")
            else:
                # Legacy format - convert to new format
                self._seen_transactions = set(transactions_data)
                self._seen_transactions_detailed = {}
                
                # Convert legacy transactions to new format with "completed" status
                for signature in self._seen_transactions:
                    self._seen_transactions_detailed[signature] = {
                        "received_signature": signature,
                        "sol_amount": 0.0,
                        "wallet_address": "unknown",
                        "status": "completed",
                        "sender_signature": None,
                        "timestamp": datetime.now().isoformat(),
                        "last_updated": datetime.now().isoformat()
                    }
                
                logger.info(f"Converted {len(self._seen_transactions)} legacy transactions to new format from file storage")
            
            if self.one_airdrop_per_user and self._airdrop_users is not None:
                users = load_json_file('airdrop_users.json', [])
                self._airdrop_users = set(users)
                logger.info(f"Loaded {len(self._airdrop_users)} airdrop users from file storage")
            
            # Load contest progress from file
            contest_data = load_json_file('contest_progress.json', {"total_spent": 0.0})
            self._processed_contest_sol = contest_data.get("total_spent", 0.0)
            logger.info(f"✅ Contest progress loaded from file: {self._processed_contest_sol:.6f} SOL")
            
            # Try to sync with PostgreSQL if available (but don't fail if it doesn't work)
            if POSTGRESQL_AVAILABLE:
                try:
                    # Try to load from PostgreSQL and merge if needed
                    pg_transactions = load_seen_transactions()
                    if isinstance(pg_transactions, dict) and len(pg_transactions) > len(self._seen_transactions_detailed):
                        logger.info("PostgreSQL has more recent data, updating from database...")
                        self._seen_transactions_detailed = pg_transactions
                        self._seen_transactions = set(pg_transactions.keys())
                    
                    # Load contest progress from PostgreSQL if available
                    pg_contest = load_contest_progress()
                    if pg_contest > self._processed_contest_sol:
                        self._processed_contest_sol = pg_contest
                        logger.info(f"✅ Updated contest progress from PostgreSQL: {self._processed_contest_sol:.6f} SOL")
                    
                    # Log storage status
                    status = get_storage_status()
                    logger.info(f"Storage status: {status['status']} (PostgreSQL: {status['postgres_connected']})")
                    
                except Exception as e:
                    logger.warning(f"PostgreSQL sync failed, using file storage only: {e}")
            
            logger.info(f"✅ Contest progress loaded from storage: {self._processed_contest_sol:.6f} SOL")
                    
        except Exception as e:
            logger.error(f"Failed to load persistent data: {e}")
    
    def _save_persistent_data(self):
        """Save persistent transaction and user data (PostgreSQL + file fallback)"""
        try:
            # Always save to files as backup, regardless of PostgreSQL status
            logger.info(f"💾 Saving {len(self._seen_transactions_detailed)} transactions to file...")
            save_result = save_json_file('seen_transactions.json', self._seen_transactions_detailed)
            logger.info(f"💾 Transaction save result: {save_result}")
            
            if self.one_airdrop_per_user and self._airdrop_users is not None:
                save_json_file('airdrop_users.json', list(self._airdrop_users))
            
            if hasattr(self, '_processed_contest_sol'):
                contest_data = {"total_spent": self._processed_contest_sol}
                save_json_file('contest_progress.json', contest_data)
                logger.debug(f"💾 Contest progress saved to file: {self._processed_contest_sol:.6f} SOL")
            
            # Also try PostgreSQL if available
            if POSTGRESQL_AVAILABLE:
                try:
                    save_seen_transactions(self._seen_transactions_detailed)
                    
                    if self.one_airdrop_per_user and self._airdrop_users is not None:
                        save_airdrop_users(self._airdrop_users)
                    
                    if hasattr(self, '_processed_contest_sol'):
                        save_contest_progress(self._processed_contest_sol)
                        logger.debug(f"💾 Contest progress saved to database: {self._processed_contest_sol:.6f} SOL")
                        
                    logger.debug("✅ Data also saved to PostgreSQL")
                except Exception as e:
                    logger.warning(f"PostgreSQL save failed, using file storage only: {e}")
                    
            logger.debug("Persistent data saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save persistent data: {e}")
    
    def _get_admin_token_account(self):
        """Get admin's token account for the monitored token"""
        try:
            if not self.admin_wallet:
                return
            
            logger.info(f"Looking for token account for mint: {self.token_mint}")
            
            # Get token accounts for admin wallet using RPC method directly
            try:
                # Create PublicKey from base58 string using proper method
                try:
                    # In modern solders, PublicKey.from_string() might be the correct method
                    if hasattr(PublicKey, 'from_string'):
                        token_mint_pubkey = PublicKey.from_string(self.token_mint)
                    else:
                        # Fallback to constructor with bytes
                        token_mint_bytes = base58.b58decode(self.token_mint)
                        token_mint_pubkey = PublicKey(token_mint_bytes)
                    
                    logger.info(f"Token mint PublicKey created successfully: {token_mint_pubkey}")
                except Exception as mint_error:
                    logger.error(f"Failed to create PublicKey from token mint: {mint_error}")
                    logger.error(f"Token mint string: {self.token_mint} (length: {len(self.token_mint)})")
                    return
                
                # Simplified RPC call to avoid parameter issues
                response = self.solana_client.get_token_accounts_by_owner(
                    self.admin_wallet.pubkey(),
                    {"mint": token_mint_pubkey}
                )
                
                logger.info(f"Token accounts response type: {type(response)}")
                logger.info(f"Token accounts response value type: {type(getattr(response, 'value', None))}")
                
                if hasattr(response, 'value') and response.value and len(response.value) > 0:
                    # Get the first token account
                    token_account_info = response.value[0]
                    logger.info(f"Token account info type: {type(token_account_info)}")
                    logger.info(f"Token account info: {token_account_info}")
                    
                    # Extract the pubkey properly
                    try:
                        # The token_account_info should have a pubkey attribute that's already a PublicKey
                        account_pubkey_str = None
                        
                        if hasattr(token_account_info, 'pubkey'):
                            # If it's already a PublicKey object, use it directly
                            if isinstance(token_account_info.pubkey, PublicKey):
                                self.admin_token_account = token_account_info.pubkey
                                logger.info(f"✅ Admin token account found (direct): {self.admin_token_account}")
                                return
                            else:
                                # If it's a string, store it for safe conversion
                                account_pubkey_str = str(token_account_info.pubkey)
                        elif hasattr(token_account_info, 'address'):
                            # Similar for address attribute
                            if isinstance(token_account_info.address, PublicKey):
                                self.admin_token_account = token_account_info.address
                                logger.info(f"✅ Admin token account found (direct): {self.admin_token_account}")
                                return
                            else:
                                account_pubkey_str = str(token_account_info.address)
                        else:
                            # If neither, try to get the account key from the response structure
                            account_key = getattr(token_account_info, 'account', {}).get('key')
                            if account_key:
                                account_pubkey_str = str(account_key)
                            else:
                                logger.error("Could not extract pubkey from token account info")
                                self.admin_token_account = None
                                return
                        
                        # If we have a string, convert it safely to PublicKey
                        if account_pubkey_str:
                            if hasattr(PublicKey, 'from_string'):
                                self.admin_token_account = PublicKey.from_string(account_pubkey_str)
                            else:
                                # Fallback to bytes method
                                account_bytes = base58.b58decode(account_pubkey_str)
                                self.admin_token_account = PublicKey(account_bytes)
                            
                            logger.info(f"✅ Admin token account found (converted): {self.admin_token_account}")
                        
                    except Exception as pk_error:
                        logger.error(f"Failed to convert pubkey: {pk_error}")
                        logger.error(f"Token account info structure: {dir(token_account_info)}")
                        logger.error(f"Account pubkey string: {account_pubkey_str}")
                        self.admin_token_account = None
                
                else:
                    logger.warning(f"❌ No token account found for admin wallet with mint {self.token_mint}")
                    logger.info("💡 The admin wallet needs to receive some CR7 tokens first to create a token account")
                    self.admin_token_account = None
                    
            except Exception as rpc_error:
                logger.error(f"RPC error getting token accounts: {rpc_error}")
                # Try alternative method using manual RPC call
                self._get_admin_token_account_manual()
                
        except Exception as e:
            logger.error(f"Failed to get admin token account: {e}")
            logger.error(f"Error type: {type(e)}")
            self.admin_token_account = None
    
    def _get_admin_token_account_manual(self):
        """Manual RPC call to get token account as fallback"""
        try:
            logger.info("Trying manual RPC call for token accounts...")
            
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getTokenAccountsByOwner",
                "params": [
                    str(self.admin_wallet.pubkey()),
                    {"mint": self.token_mint},
                    {"encoding": "jsonParsed"}
                ]
            }
            
            response = requests.post(self.rpc_url, json=payload, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if "result" in data and data["result"]["value"]:
                    token_accounts = data["result"]["value"]
                    if len(token_accounts) > 0:
                        # Get the first token account's pubkey and convert safely
                        account_pubkey_str = token_accounts[0]["pubkey"]
                        
                        try:
                            if hasattr(PublicKey, 'from_string'):
                                self.admin_token_account = PublicKey.from_string(account_pubkey_str)
                            else:
                                # Fallback to bytes method
                                account_bytes = base58.b58decode(account_pubkey_str)
                                self.admin_token_account = PublicKey(account_bytes)
                            
                            logger.info(f"✅ Admin token account found via manual RPC: {self.admin_token_account}")
                        except Exception as convert_error:
                            logger.error(f"Failed to convert manual RPC pubkey: {convert_error}")
                            self.admin_token_account = None
                    else:
                        logger.warning("No token accounts found via manual RPC")
                        self.admin_token_account = None
                else:
                    logger.error(f"Manual RPC error: {data}")
                    self.admin_token_account = None
            else:
                logger.error(f"Manual RPC HTTP error: {response.status_code}")
                self.admin_token_account = None
                
        except Exception as e:
            logger.error(f"Manual token account lookup failed: {e}")
            self.admin_token_account = None
    
    async def transfer_tokens_to_buyer(self, buyer_address: str, token_amount: int) -> bool:
        """Transfer tokens to buyer wallet automatically using modern Solana SDK"""
        try:
            if not SOLANA_SDK_AVAILABLE:
                logger.warning("Solana SDK not available - skipping token transfer")
                return False
                
            if not self.admin_wallet or not self.admin_token_account:
                logger.warning("Admin wallet not configured - skipping token transfer")
                return False
            
            # Check current admin token balance before attempting transfer
            current_balance = self.get_admin_token_balance()
            if current_balance < token_amount:
                logger.warning(f"❌ Insufficient tokens - Need {token_amount:,}, have {current_balance:,}")
                return False
            
            # Get buyer's token account using safe PublicKey creation
            try:
                if hasattr(PublicKey, 'from_string'):
                    buyer_pubkey = PublicKey.from_string(buyer_address)
                else:
                    buyer_bytes = base58.b58decode(buyer_address)
                    buyer_pubkey = PublicKey(buyer_bytes)
            except Exception as buyer_error:
                logger.error(f"Failed to create buyer PublicKey: {buyer_error}")
                return False
            buyer_token_account = await self._get_or_create_buyer_token_account(buyer_pubkey)
            
            if not buyer_token_account:
                # Use a simple deterministic ATA address
                logger.info(f"🔨 Creating deterministic ATA for {buyer_address}")
                buyer_token_account = await self._create_deterministic_ata(buyer_pubkey)
                
                if not buyer_token_account:
                    logger.error(f"❌ Could not create any token account for buyer {buyer_address}")
                    return False
            
            # Create token mint PublicKey safely
            try:
                if hasattr(PublicKey, 'from_string'):
                    token_mint_pubkey = PublicKey.from_string(self.token_mint)
                else:
                    mint_bytes = base58.b58decode(self.token_mint)
                    token_mint_pubkey = PublicKey(mint_bytes)
            except Exception as mint_error:
                logger.error(f"Failed to create token mint PublicKey: {mint_error}")
                return False
            
            # Create modern SPL token transfer instruction
            # Using raw instruction data for SPL token transfer
            try:
                if hasattr(PublicKey, 'from_string'):
                    token_program_id = PublicKey.from_string("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
                else:
                    program_bytes = base58.b58decode("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
                    token_program_id = PublicKey(program_bytes)
            except Exception as program_error:
                logger.error(f"Failed to create token program PublicKey: {program_error}")
                return False
            
            # Check if we need to create ATA and build instructions accordingly
            instructions = []
            ata_created_in_transaction = False
            
            # Add priority fee instruction to ensure transaction gets included
            try:
                # Create compute budget program ID
                compute_budget_program = PublicKey.from_string("ComputeBudget111111111111111111111111111111")
                
                # Get fixed priority fee of 0.000005 SOL
                dynamic_priority_fee = self.get_dynamic_priority_fee()
                
                # Set compute unit price (priority fee) - Fixed 0.000005 SOL fee
                priority_fee_ix_data = bytes([3]) + dynamic_priority_fee.to_bytes(8, 'little')  # SetComputeUnitPrice instruction
                priority_fee_instruction = Instruction(
                    program_id=compute_budget_program,
                    accounts=[],
                    data=priority_fee_ix_data
                )
                instructions.append(priority_fee_instruction)
                
                # Set compute unit limit - increase to handle token transfers + potential ATA creation
                compute_limit_ix_data = bytes([2]) + (600000).to_bytes(4, 'little')  # SetComputeUnitLimit instruction - higher limit
                compute_limit_instruction = Instruction(
                    program_id=compute_budget_program,
                    accounts=[],
                    data=compute_limit_ix_data
                )
                instructions.append(compute_limit_instruction)
                
                logger.info("✅ Added priority fee instructions")
            except Exception as priority_error:
                logger.warning(f"Could not add priority fee instructions: {priority_error}")
                logger.info("Proceeding without priority fees")
            
            # Use manual RPC to check if ATA account already exists
            logger.info(f"🔍 Checking if ATA {buyer_token_account} already exists...")
            try:
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getAccountInfo",
                    "params": [
                        str(buyer_token_account),
                        {"encoding": "base64"}
                    ]
                }
                
                response = requests.post(self.rpc_url, json=payload, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if data.get("result") and data["result"].get("value"):
                        logger.info(f"✅ ATA already exists: {buyer_token_account}")
                        # Account exists, no need to create
                    else:
                        logger.info(f"🔨 ATA doesn't exist, will create: {buyer_token_account}")
                        # Create ATA creation instruction
                        create_ata_instruction = await self._create_ata_instruction(buyer_pubkey, buyer_token_account)
                        if create_ata_instruction:
                            instructions.append(create_ata_instruction)
                            ata_created_in_transaction = True
                            logger.info(f"✅ ATA creation instruction added")
                        else:
                            logger.error("❌ Failed to create ATA instruction")
                            return False
                else:
                    logger.warning(f"Could not check ATA existence (HTTP {response.status_code}), assuming it needs creation")
                    # Create ATA as safety measure
                    create_ata_instruction = await self._create_ata_instruction(buyer_pubkey, buyer_token_account)
                    if create_ata_instruction:
                        instructions.append(create_ata_instruction)
                        ata_created_in_transaction = True
                        
            except Exception as ata_check_error:
                logger.warning(f"Could not check ATA existence: {ata_check_error}, creating as safety measure")
                # Create ATA as safety measure
                try:
                    create_ata_instruction = await self._create_ata_instruction(buyer_pubkey, buyer_token_account)
                    if create_ata_instruction:
                        instructions.append(create_ata_instruction)
                        ata_created_in_transaction = True
                except Exception as ata_error:
                    logger.warning(f"Could not create ATA instruction: {ata_error}")
                    logger.info("Proceeding without ATA creation - assuming account exists")
            
            # Convert token amount to raw units (multiply by 10^decimals)
            raw_token_amount = int(token_amount * (10 ** 9))  # CR7 token has 9 decimals - ensure integer
            logger.info(f"🔍 Converting {token_amount} tokens to raw amount: {raw_token_amount}")
            
            # SPL Token Transfer instruction (using standard Transfer, not TransferChecked)
            instruction_data = bytes([
                3,  # Transfer instruction
                *raw_token_amount.to_bytes(8, 'little'),  # amount in raw units
            ])
            
            accounts = [
                AccountMeta(pubkey=self.admin_token_account, is_signer=False, is_writable=True),   # source
                AccountMeta(pubkey=buyer_token_account, is_signer=False, is_writable=True),        # destination
                AccountMeta(pubkey=self.admin_wallet.pubkey(), is_signer=True, is_writable=False), # owner
            ]
            
            transfer_instruction = Instruction(
                program_id=token_program_id,
                accounts=accounts,
                data=instruction_data
            )
            
            instructions.append(transfer_instruction)
            
            # Retry mechanism: Try up to 3 times with fresh blockhashes
            max_attempts = 3
            for attempt in range(max_attempts):
                logger.info(f"🔄 Attempt {attempt + 1}/{max_attempts} to send transaction with fresh blockhash")
                
                try:
                    # Get latest blockhash for the transaction using manual RPC call
                    # Do this RIGHT before signing to minimize expiry window
                    logger.info("🔍 Getting FRESH latest blockhash via manual RPC...")
                    payload = {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "getLatestBlockhash",
                        "params": [
                            {
                                "commitment": "confirmed"  # Use confirmed instead of processed for more reliability
                            }
                        ]
                    }
                    
                    response = requests.post(self.rpc_url, json=payload, timeout=5)  # Very short timeout for speed
                    if response.status_code != 200:
                        logger.error(f"Failed to get blockhash: HTTP {response.status_code}")
                        if attempt == max_attempts - 1:
                            return None
                        continue
                        
                    data = response.json()
                    if not data.get("result") or not data["result"].get("value"):
                        logger.error("No blockhash in response")
                        if attempt == max_attempts - 1:
                            return None
                        continue
                        
                    latest_blockhash_str = data["result"]["value"]["blockhash"]
                    logger.info(f"🔍 Got FRESH blockhash string: {latest_blockhash_str[:8]}...")
                    
                    # Convert string to Hash object
                    latest_blockhash = Hash.from_string(latest_blockhash_str)
                    logger.info(f"🔍 Converted to Hash object: {latest_blockhash}")
                    
                    # Create, sign and send transaction IMMEDIATELY after getting blockhash
                    logger.info("⚡ Creating transaction for simulation...")
                    message = Message.new_with_blockhash(
                        instructions,
                        self.admin_wallet.pubkey(),
                        latest_blockhash
                    )
                    
                    transaction = Transaction.new_unsigned(message)
                    
                    # STEP 1: Simulate transaction BEFORE signing to validate it will work
                    logger.info("🔬 Simulating transaction before signing...")
                    simulation_success = await self._simulate_transaction(transaction, latest_blockhash)
                    if not simulation_success:
                        logger.error("❌ Transaction simulation failed - skipping this attempt")
                        if attempt == max_attempts - 1:
                            return None
                        continue
                    
                    logger.info("✅ Transaction simulation successful - proceeding with signing...")
                    
                    # STEP 2: Sign transaction immediately after successful simulation
                    try:
                        # Try new API (just keypair)
                        transaction.sign([self.admin_wallet])
                    except TypeError:
                        # Fallback to old API (keypair + blockhash)
                        transaction.sign([self.admin_wallet], latest_blockhash)
                    
                    # STEP 3: Get the expected signature from our signed transaction
                    expected_signature = str(transaction.signatures[0])
                    logger.info(f"🔍 Expected signature from our signed transaction: {expected_signature}")
                    
                    # STEP 4: Send transaction IMMEDIATELY after signing to prevent expiry
                    logger.info("🚀 Sending signed transaction IMMEDIATELY...")
                    returned_signature = await self._send_transaction_and_verify_signature(transaction, expected_signature, token_amount, buyer_address, ata_created_in_transaction)
                    if returned_signature:
                        return returned_signature
                    
                    # If we failed, wait before retry (except on last attempt)
                    if attempt < max_attempts - 1:
                        logger.info(f"⏳ Waiting 2 seconds before retry {attempt + 2}...")
                        await asyncio.sleep(2)
                        
                except Exception as attempt_error:
                    logger.error(f"❌ Attempt {attempt + 1} failed: {attempt_error}")
                    if attempt == max_attempts - 1:
                        logger.error("❌ All retry attempts failed")
                        return None
                    
                    # Wait before retry (except on last attempt)
                    if attempt < max_attempts - 1:
                        logger.info(f"⏳ Waiting 2 seconds before retry {attempt + 2}...")
                        await asyncio.sleep(2)
            
            return None
                
        except Exception as e:
            logger.error(f"Token transfer failed: {e}")
            return None
    
    async def _simulate_transaction(self, transaction, latest_blockhash):
        """Simulate transaction before signing to validate it will work"""
        try:
            # Serialize the unsigned transaction for simulation
            import base64
            serialized_tx = base64.b64encode(bytes(transaction)).decode('utf-8')
            
            # Simulate via RPC call
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "simulateTransaction",
                "params": [
                    serialized_tx,
                    {
                        "encoding": "base64",
                        "commitment": "processed",
                        "sigVerify": False,  # Don't verify signatures for simulation
                        "replaceRecentBlockhash": True  # Allow RPC to replace blockhash for simulation
                    }
                ]
            }
            
            response = requests.post(self.quicknode_rpc, json=payload, timeout=8)
            
            if response.status_code == 200:
                data = response.json()
                if "result" in data and data["result"]:
                    result = data["result"]["value"]
                    
                    # Check if simulation was successful
                    if result.get("err") is None:
                        logger.info("✅ Transaction simulation successful")
                        # Log compute units used for debugging
                        units_consumed = result.get("unitsConsumed", "unknown")
                        logger.info(f"🔍 Simulation used {units_consumed} compute units")
                        return True
                    else:
                        error = result.get("err")
                        logger.error(f"❌ Transaction simulation failed with error: {error}")
                        return False
                else:
                    error_msg = data.get('error', {})
                    logger.error(f"❌ Simulation RPC error: {error_msg}")
                    return False
            else:
                logger.error(f"❌ Simulation HTTP error: {response.status_code}")
                return False
                
        except Exception as sim_error:
            logger.error(f"❌ Simulation exception: {sim_error}")
            return False

    async def _send_transaction_and_verify_signature(self, transaction, expected_signature, token_amount, buyer_address, ata_created_in_transaction):
        """Send transaction and verify the returned signature matches our expected signature"""
        try:
            # Serialize the signed transaction to base64
            import base64
            serialized_tx = base64.b64encode(bytes(transaction)).decode('utf-8')
            
            # Send via manual RPC call
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "sendTransaction",
                "params": [
                    serialized_tx,
                    {
                        "skipPreflight": False,
                        "preflightCommitment": "processed",
                        "encoding": "base64",
                        "maxRetries": 3
                    }
                ]
            }
            
            logger.info("⚡ Sending signed transaction...")
            response = requests.post(self.quicknode_rpc, json=payload, timeout=10)
            
            logger.info(f"🔍 RPC Response Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"🔍 RPC Response Data: {data}")
                
                if "result" in data and data["result"]:
                    returned_signature = data["result"]
                    logger.info(f"🔍 Returned signature from RPC: {returned_signature}")
                    logger.info(f"🔍 Expected signature from our transaction: {expected_signature}")
                    
                    # CRITICAL CHECK: Verify signatures match
                    if returned_signature == expected_signature:
                        logger.info("✅ SIGNATURE MATCH! RPC returned our exact signed transaction signature")
                        
                        # Fast verification with shorter timeouts
                        if await self._verify_transaction_success_fast(returned_signature):
                            if ata_created_in_transaction:
                                logger.info(f"🎉 Token transfer with ATA creation successful: {returned_signature}")
                                logger.info(f"✅ Created token account and transferred {token_amount} tokens to {buyer_address}")
                            else:
                                logger.info(f"🎉 Token transfer successful: {returned_signature}")
                                logger.info(f"✅ Transferred {token_amount} tokens to {buyer_address}")
                            return returned_signature
                        else:
                            logger.error(f"❌ Signature matches but transaction verification failed: {returned_signature}")
                            logger.error(f"❌ This likely means the transaction was dropped due to blockhash expiry or network issues")
                            return None
                    else:
                        logger.error(f"❌ SIGNATURE MISMATCH! Network returned different signature!")
                        logger.error(f"❌ This indicates the network processed a different transaction")
                        logger.error(f"❌ Expected: {expected_signature}")
                        logger.error(f"❌ Returned: {returned_signature}")
                        return None
                elif "error" in data:
                    error_info = data["error"]
                    error_code = error_info.get("code", "unknown")
                    error_message = error_info.get("message", "unknown error")
                    logger.error(f"❌ Transaction submission REJECTED by RPC!")
                    logger.error(f"❌ Error Code: {error_code}")
                    logger.error(f"❌ Error Message: {error_message}")
                    logger.error(f"❌ Full error data: {error_info}")
                    return None
                else:
                    logger.error(f"❌ Unexpected RPC response format: {data}")
                    return None
            else:
                logger.error(f"❌ RPC call failed: HTTP {response.status_code}")
                return None
                
        except Exception as send_error:
            logger.error(f"❌ Failed to send and verify transaction: {send_error}")
            return None

    async def _send_transaction_immediately(self, transaction, token_amount, buyer_address, ata_created_in_transaction):
        """Send transaction immediately with minimal latency and fast verification"""
        try:
            # Serialize the transaction to base64
            import base64
            serialized_tx = base64.b64encode(bytes(transaction)).decode('utf-8')
            
            # Send via manual RPC call with optimized settings for maximum speed
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "sendTransaction",
                "params": [
                    serialized_tx,
                    {
                        "skipPreflight": False,  # Keep preflight for error detection
                        "preflightCommitment": "processed",  # Use faster commitment
                        "encoding": "base64",
                        "maxRetries": 3  # Fewer retries for speed
                    }
                ]
            }
            
            logger.info("⚡ Sending transaction with minimal latency...")
            response = requests.post(self.quicknode_rpc, json=payload, timeout=10)  # Short timeout
            
            logger.info(f"🔍 RPC Response Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"🔍 RPC Response Data: {data}")
                
                if "result" in data and data["result"]:
                    signature = data["result"]
                    logger.info(f"🔍 Got signature from RPC: {signature}")
                    
                    # Fast verification with shorter timeouts
                    if await self._verify_transaction_success_fast(signature):
                        if ata_created_in_transaction:
                            logger.info(f"🎉 Token transfer with ATA creation successful: {signature}")
                            logger.info(f"✅ Created token account and transferred {token_amount} tokens to {buyer_address}")
                        else:
                            logger.info(f"🎉 Token transfer successful: {signature}")
                            logger.info(f"✅ Transferred {token_amount} tokens to {buyer_address}")
                        return signature  # Return verified signature
                    else:
                        logger.error(f"❌ Transaction signature returned but verification failed: {signature}")
                        return None
                else:
                    error_msg = data.get('error', {})
                    logger.error(f"❌ Transaction submission failed with error: {error_msg}")
                    return None
            else:
                logger.error(f"RPC call failed: HTTP {response.status_code}")
                return None
                
        except Exception as send_error:
            logger.error(f"Failed to send transaction immediately: {send_error}")
            return None

    async def _verify_transaction_success_fast(self, signature: str, max_retries: int = 20) -> bool:
        """Enhanced verification: Check every 10 seconds for up to 200 seconds (50-200 second range)"""
        try:
            logger.info(f"🔍 Starting enhanced verification for {signature[:12]}... (up to 200 seconds)")
            
            for attempt in range(max_retries):
                # Wait 10 seconds between each check
                await asyncio.sleep(10)
                
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getTransaction",
                    "params": [
                        signature,
                        {
                            "encoding": "jsonParsed",
                            "commitment": "confirmed",  # Use confirmed for better reliability
                            "maxSupportedTransactionVersion": 0
                        }
                    ]
                }
                
                try:
                    response = requests.post(self.quicknode_rpc, json=payload, timeout=15)
                    
                    if response.status_code == 200:
                        data = response.json()
                        if "result" in data and data["result"]:
                            transaction = data["result"]
                            
                            # Check if transaction succeeded (no error)
                            meta = transaction.get("meta", {})
                            if meta.get("err") is None:
                                elapsed_time = (attempt + 1) * 10
                                logger.info(f"✅ Transaction verified as successful after {elapsed_time} seconds: {signature}")
                                return True
                            else:
                                logger.error(f"❌ Transaction failed on-chain: {meta.get('err')}")
                                return False
                        else:
                            elapsed_time = (attempt + 1) * 10
                            logger.info(f"🔍 Transaction not found yet after {elapsed_time} seconds (attempt {attempt + 1}/{max_retries})")
                            
                            # Continue checking until max_retries reached
                            if attempt == max_retries - 1:
                                logger.error(f"❌ Transaction not found after {max_retries * 10} seconds: {signature}")
                                return False
                    else:
                        logger.error(f"RPC error during verification: HTTP {response.status_code}")
                        if attempt == max_retries - 1:
                            return False
                        
                except Exception as verify_error:
                    logger.error(f"Error during verification attempt {attempt + 1}: {verify_error}")
                    if attempt == max_retries - 1:
                        return False
                        
        except Exception as e:
            logger.error(f"Transaction verification failed: {e}")
            return False
    
    async def _verify_transaction_success(self, signature: str, max_retries: int = 5) -> bool:
        """Verify that a transaction actually succeeded on-chain"""
        try:
            for attempt in range(max_retries):
                # Wait a moment for transaction to be processed
                await asyncio.sleep(3 + attempt * 2)  # More progressive backoff
                
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getTransaction",
                    "params": [
                        signature,
                        {
                            "encoding": "jsonParsed",
                            "commitment": "confirmed"
                        }
                    ]
                }
                
                try:
                    response = requests.post(self.quicknode_rpc, json=payload, timeout=30)  # Increased timeout
                    
                    if response.status_code == 200:
                        data = response.json()
                        if "result" in data and data["result"]:
                            transaction = data["result"]
                            
                            # Check if transaction succeeded (no error)
                            meta = transaction.get("meta", {})
                            if meta.get("err") is None:
                                logger.info(f"✅ Transaction verified successful on-chain: {signature[:8]}...")
                                return True
                            else:
                                logger.error(f"❌ Transaction failed on-chain: {meta.get('err')}")
                                return False
                        elif attempt == max_retries - 1:
                            # Transaction not found after all retries - this means it failed or never was submitted
                            logger.error(f"❌ Transaction not found on blockchain after {max_retries} attempts: {signature[:8]}...")
                            logger.error(f"❌ This signature does not exist on the blockchain - transaction failed")
                            return False  # Return False because transaction doesn't exist on-chain
                    else:
                        logger.warning(f"⚠️ RPC error checking transaction (attempt {attempt + 1}): HTTP {response.status_code}")
                        
                except requests.Timeout:
                    logger.warning(f"⚠️ RPC timeout checking transaction (attempt {attempt + 1})")
                except Exception as req_error:
                    logger.warning(f"⚠️ RPC request error (attempt {attempt + 1}): {req_error}")
                
            # If we got here after all retries, the transaction failed verification
            logger.error(f"❌ Could not verify transaction after all retries: {signature[:8]}...")
            logger.error(f"❌ Signature does not exist on blockchain - transaction failed")
            return False  # Return False because transaction verification failed
            
        except Exception as e:
            logger.error(f"❌ Error verifying transaction {signature[:8]}...: {e}")
            logger.error(f"❌ Transaction verification failed due to error")
            return False  # Return False on verification error
            return True
    
    async def _get_or_create_buyer_token_account(self, buyer_pubkey: PublicKey) -> PublicKey:
        """Get or create buyer's token account using manual RPC call"""
        try:
            # Use manual RPC call since SDK has parameter formatting issues
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getTokenAccountsByOwner",
                "params": [
                    str(buyer_pubkey),
                    {"mint": self.token_mint},
                    {"encoding": "jsonParsed"}
                ]
            }
            
            response = requests.post(self.rpc_url, json=payload, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if "result" in data and data["result"]["value"]:
                    token_accounts = data["result"]["value"]
                    if len(token_accounts) > 0:
                        # Get the first token account's pubkey and convert safely
                        account_pubkey_str = token_accounts[0]["pubkey"]
                        
                        try:
                            if hasattr(PublicKey, 'from_string'):
                                buyer_token_account = PublicKey.from_string(account_pubkey_str)
                            else:
                                account_bytes = base58.b58decode(account_pubkey_str)
                                buyer_token_account = PublicKey(account_bytes)
                            
                            logger.info(f"✅ Buyer token account found: {buyer_token_account}")
                            return buyer_token_account
                        except Exception as convert_error:
                            logger.error(f"Failed to convert buyer token account pubkey: {convert_error}")
                            return None
                    else:
                        logger.warning(f"No token account found for buyer {buyer_pubkey}")
                        logger.info("💡 Buyer needs to create a token account first (or will be created automatically)")
                        return None
                else:
                    logger.error(f"RPC error getting buyer token accounts: {data}")
                    return None
            else:
                logger.error(f"HTTP error getting buyer token accounts: {response.status_code}")
                return None
            
        except Exception as e:
            logger.error(f"Failed to get buyer token account: {e}")
            return None
    
    async def _create_deterministic_ata(self, buyer_pubkey: PublicKey) -> PublicKey:
        """Create proper Associated Token Account address using standard Solana derivation"""
        try:
            import base58
            
            # Standard Solana ATA derivation
            # ATA = find_program_address([owner, TOKEN_PROGRAM_ID, mint], ASSOCIATED_TOKEN_PROGRAM_ID)
            
            TOKEN_PROGRAM_ID = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
            ASSOCIATED_TOKEN_PROGRAM_ID = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
            
            # Method 1: Try find_program_address if available
            try:
                from solders.pubkey import find_program_address
                
                # Create proper seeds for ATA derivation
                owner_bytes = bytes(buyer_pubkey)
                token_program_bytes = base58.b58decode(TOKEN_PROGRAM_ID)
                mint_bytes = base58.b58decode(self.token_mint)
                
                seeds = [owner_bytes, token_program_bytes, mint_bytes]
                ata_program_id = PublicKey(base58.b58decode(ASSOCIATED_TOKEN_PROGRAM_ID))
                
                ata_address, bump = find_program_address(seeds, ata_program_id)
                logger.info(f"✅ Created proper ATA using find_program_address: {ata_address}")
                return ata_address
                
            except ImportError:
                logger.info("find_program_address not available, trying spl-token method")
            
            # Method 2: Try spl-token library
            try:
                from spl.token.instructions import get_associated_token_address
                
                mint_pubkey = PublicKey(base58.b58decode(self.token_mint))
                ata_address = get_associated_token_address(buyer_pubkey, mint_pubkey)
                logger.info(f"✅ Created proper ATA using spl-token: {ata_address}")
                return ata_address
                
            except ImportError:
                logger.info("spl-token not available, using manual PDA derivation")
            
            # Method 3: Manual Program Derived Address (PDA) calculation
            # This follows the exact same logic as Solana's find_program_address
            import hashlib
            
            owner_bytes = bytes(buyer_pubkey)
            token_program_bytes = base58.b58decode(TOKEN_PROGRAM_ID)
            mint_bytes = base58.b58decode(self.token_mint)
            ata_program_bytes = base58.b58decode(ASSOCIATED_TOKEN_PROGRAM_ID)
            
            # Find valid PDA by testing bump seeds (standard Solana approach)
            for bump in range(256):
                seeds = owner_bytes + token_program_bytes + mint_bytes + bytes([bump])
                hash_input = seeds + ata_program_bytes + b"ProgramDerivedAddress"
                
                hash_result = hashlib.sha256(hash_input).digest()
                
                # Check if this is a valid point (off the Ed25519 curve)
                # A valid PDA should have the high bit clear
                if hash_result[31] & 0x80 == 0:
                    # This is not on the curve, so it's a valid PDA
                    ata_address = PublicKey(hash_result)
                    logger.info(f"✅ Created proper ATA using manual PDA (bump={bump}): {ata_address}")
                    return ata_address
            
            # If we get here, something went wrong
            logger.error("Failed to find valid PDA for ATA")
            return None
            
        except Exception as e:
            logger.error(f"Failed to create proper ATA: {e}")
            return None

    def _derive_simple_ata(self, owner_pubkey: PublicKey) -> PublicKey:
        """Derive proper ATA address using standard Solana method"""
        try:
            # This should use the same logic as _create_deterministic_ata
            # but in sync form for compatibility
            import base58
            import hashlib
            
            TOKEN_PROGRAM_ID = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
            ASSOCIATED_TOKEN_PROGRAM_ID = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
            
            # Method 1: Try find_program_address
            try:
                from solders.pubkey import find_program_address
                
                owner_bytes = bytes(owner_pubkey)
                token_program_bytes = base58.b58decode(TOKEN_PROGRAM_ID)
                mint_bytes = base58.b58decode(self.token_mint)
                
                seeds = [owner_bytes, token_program_bytes, mint_bytes]
                ata_program_id = PublicKey(base58.b58decode(ASSOCIATED_TOKEN_PROGRAM_ID))
                
                ata_address, bump = find_program_address(seeds, ata_program_id)
                logger.info(f"✅ Derived proper ATA: {ata_address}")
                return ata_address
                
            except ImportError:
                pass
            
            # Method 2: Manual PDA derivation
            owner_bytes = bytes(owner_pubkey)
            token_program_bytes = base58.b58decode(TOKEN_PROGRAM_ID)
            mint_bytes = base58.b58decode(self.token_mint)
            ata_program_bytes = base58.b58decode(ASSOCIATED_TOKEN_PROGRAM_ID)
            
            # Find valid PDA
            for bump in range(256):
                seeds = owner_bytes + token_program_bytes + mint_bytes + bytes([bump])
                hash_input = seeds + ata_program_bytes + b"ProgramDerivedAddress"
                hash_result = hashlib.sha256(hash_input).digest()
                
                if hash_result[31] & 0x80 == 0:  # Valid PDA (off-curve)
                    ata_address = PublicKey(hash_result)
                    logger.info(f"✅ Derived proper ATA manually (bump={bump}): {ata_address}")
                    return ata_address
            
            logger.error("Failed to derive valid ATA")
            return None
            
        except Exception as e:
            logger.error(f"Failed to create simple ATA: {e}")
            return None
    
    async def _simple_ata_creation(self, owner_pubkey: PublicKey) -> PublicKey:
        """Simplified ATA creation that should work in cloud environments"""
        try:
            # First, try to derive the correct ATA address
            ata_address = self._derive_simple_ata(owner_pubkey)
            
            if ata_address:
                logger.info(f"✅ Will use ATA address: {ata_address}")
                return ata_address
            else:
                return None
                
        except Exception as e:
            logger.error(f"Simple ATA creation failed: {e}")
            return None

    async def _create_ata_for_buyer(self, buyer_pubkey: PublicKey) -> PublicKey:
        """Create Associated Token Account for buyer and return the address"""
        try:
            # Derive the ATA address using the standard method
            ata_address = self._derive_ata_address(buyer_pubkey)
            
            if ata_address:
                logger.info(f"✅ Derived ATA address for buyer: {ata_address}")
                return ata_address
            else:
                logger.error("Failed to derive ATA address")
                return None
                
        except Exception as e:
            logger.error(f"Failed to create ATA for buyer: {e}")
            return None
    
    def _derive_ata_address(self, owner_pubkey: PublicKey) -> PublicKey:
        """Derive Associated Token Account address"""
        try:
            # Create token mint PublicKey safely
            try:
                if hasattr(PublicKey, 'from_string'):
                    token_mint_pubkey = PublicKey.from_string(self.token_mint)
                else:
                    mint_bytes = base58.b58decode(self.token_mint)
                    token_mint_pubkey = PublicKey(mint_bytes)
            except Exception as mint_error:
                logger.error(f"Failed to create token mint PublicKey: {mint_error}")
                return None
            
            # Program IDs
            try:
                if hasattr(PublicKey, 'from_string'):
                    ata_program_id = PublicKey.from_string("ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL")
                    token_program_id = PublicKey.from_string("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
                else:
                    ata_program_bytes = base58.b58decode("ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL")
                    ata_program_id = PublicKey(ata_program_bytes)
                    token_program_bytes = base58.b58decode("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
                    token_program_id = PublicKey(token_program_bytes)
            except Exception as program_error:
                logger.error(f"Failed to create program PublicKeys: {program_error}")
                return None
            
            # Derive ATA address using standard Solana method
            try:
                # Try multiple methods to get ATA address
                
                # Method 1: Use find_program_address if available
                try:
                    from solders.pubkey import find_program_address
                    seeds = [
                        bytes(owner_pubkey),
                        bytes(token_program_id), 
                        bytes(token_mint_pubkey)
                    ]
                    ata_address, _ = find_program_address(seeds, ata_program_id)
                    logger.info(f"✅ ATA derived using find_program_address: {ata_address}")
                    return ata_address
                except ImportError:
                    logger.info("find_program_address not available, trying alternative method")
                
                # Method 2: Use spl-token library if available
                try:
                    from spl.token.instructions import get_associated_token_address
                    ata_address = get_associated_token_address(owner_pubkey, token_mint_pubkey)
                    logger.info(f"✅ ATA derived using spl-token library: {ata_address}")
                    return ata_address
                except ImportError:
                    logger.info("spl-token library not available, trying manual calculation")
                
                # Method 3: Manual PDA derivation following Solana standard
                import base58
                import hashlib
                
                # Standard ATA derivation seeds
                owner_bytes = bytes(owner_pubkey)
                program_bytes = base58.b58decode("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
                mint_bytes = bytes(token_mint_pubkey)
                ata_program_bytes = base58.b58decode("ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL")
                
                # Find valid PDA by testing bump seeds
                for bump in range(256):
                    seeds = owner_bytes + program_bytes + mint_bytes + bytes([bump])
                    hash_input = seeds + ata_program_bytes + b"ProgramDerivedAddress"
                    hash_result = hashlib.sha256(hash_input).digest()
                    
                    # Check if this is a valid PDA (off the Ed25519 curve)
                    if hash_result[31] & 0x80 == 0:
                        ata_address = PublicKey(hash_result)
                        logger.info(f"✅ ATA derived using manual PDA (bump={bump}): {ata_address}")
                        return ata_address
                
                logger.error("Failed to find valid PDA for ATA")
                return None
                
            except Exception as derive_error:
                logger.error(f"All ATA derivation methods failed: {derive_error}")
                return None
            except Exception as derive_error:
                logger.error(f"Failed to derive ATA address: {derive_error}")
                return None
                
        except Exception as e:
            logger.error(f"Error in ATA derivation: {e}")
            return None
    
    async def _create_ata_instruction(self, owner_pubkey: PublicKey, ata_address: PublicKey) -> "Instruction":
        """Create instruction to create Associated Token Account"""
        try:
            # Create required PublicKeys
            try:
                if hasattr(PublicKey, 'from_string'):
                    ata_program_id = PublicKey.from_string("ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL")
                    token_program_id = PublicKey.from_string("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
                    system_program_id = PublicKey.from_string("11111111111111111111111111111111")
                    rent_sysvar_id = PublicKey.from_string("SysvarRent111111111111111111111111111111111")
                    token_mint_pubkey = PublicKey.from_string(self.token_mint)
                else:
                    ata_program_bytes = base58.b58decode("ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL")
                    ata_program_id = PublicKey(ata_program_bytes)
                    token_program_bytes = base58.b58decode("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")
                    token_program_id = PublicKey(token_program_bytes)
                    system_program_bytes = base58.b58decode("11111111111111111111111111111111")
                    system_program_id = PublicKey(system_program_bytes)
                    rent_sysvar_bytes = base58.b58decode("SysvarRent111111111111111111111111111111111")
                    rent_sysvar_id = PublicKey(rent_sysvar_bytes)
                    mint_bytes = base58.b58decode(self.token_mint)
                    token_mint_pubkey = PublicKey(mint_bytes)
            except Exception as pubkey_error:
                logger.error(f"Failed to create PublicKeys for ATA instruction: {pubkey_error}")
                return None
            
            # Create ATA instruction data (CreateAssociatedTokenAccount has no data)
            instruction_data = bytes()
            
            # Accounts for CreateAssociatedTokenAccount instruction
            accounts = [
                AccountMeta(pubkey=self.admin_wallet.pubkey(), is_signer=True, is_writable=True),   # payer
                AccountMeta(pubkey=ata_address, is_signer=False, is_writable=True),                # associated_token_account
                AccountMeta(pubkey=owner_pubkey, is_signer=False, is_writable=False),              # owner
                AccountMeta(pubkey=token_mint_pubkey, is_signer=False, is_writable=False),         # mint
                AccountMeta(pubkey=system_program_id, is_signer=False, is_writable=False),         # system_program
                AccountMeta(pubkey=token_program_id, is_signer=False, is_writable=False),          # token_program
                AccountMeta(pubkey=rent_sysvar_id, is_signer=False, is_writable=False),            # rent
            ]
            
            create_ata_instruction = Instruction(
                program_id=ata_program_id,
                accounts=accounts,
                data=instruction_data
            )
            
            logger.info(f"✅ Created ATA instruction for {ata_address}")
            return create_ata_instruction
            
        except Exception as e:
            logger.error(f"Failed to create ATA instruction: {e}")
            return None
    
    def get_presale_countdown(self) -> dict:
        """Calculate presale countdown from configured end date"""
        try:
            from datetime import datetime, timezone
            import pytz
            
            # Parse presale end date
            presale_end = datetime.strptime(self.presale_end_date, "%Y-%m-%d %H:%M:%S")
            
            # Set timezone
            if self.presale_timezone == "UTC":
                presale_end = presale_end.replace(tzinfo=timezone.utc)
            else:
                tz = pytz.timezone(self.presale_timezone)
                presale_end = tz.localize(presale_end)
            
            # Get current time in UTC
            now = datetime.now(timezone.utc)
            
            # Calculate difference
            time_diff = presale_end - now
            
            if time_diff.total_seconds() <= 0:
                return {
                    "days": 0,
                    "hours": 0,
                    "minutes": 0,
                    "seconds": 0,
                    "ended": True
                }
            
            # Extract days, hours, minutes, seconds
            days = time_diff.days
            hours, remainder = divmod(time_diff.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            
            return {
                "days": days,
                "hours": hours,
                "minutes": minutes,
                "seconds": seconds,
                "ended": False
            }
            
        except Exception as e:
            logger.error(f"Failed to calculate presale countdown: {e}")
            # Return default countdown if error
            return {
                "days": 2,
                "hours": 15,
                "minutes": 30,
                "seconds": 0,
                "ended": False
            }
    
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

    def _setup_telegram_commands(self):
        """Setup Telegram command handlers"""
        try:
            # For now, let's disable the separate command handling and use a simpler approach
            # We'll handle commands manually when needed
            logger.info("✅ Telegram commands ready (manual handling mode)")
        except Exception as e:
            logger.error(f"❌ Failed to setup Telegram commands: {e}")
            self.telegram_app = None

    async def start_telegram_polling(self):
        """Start Telegram command polling in background"""
        if self.telegram_app:
            try:
                logger.info("🤖 Starting Telegram command polling...")
                # Use run_polling with proper async handling
                await self.telegram_app.run_polling(drop_pending_updates=True)
            except Exception as e:
                logger.error(f"❌ Telegram polling error: {e}")
        else:
            logger.warning("⚠️ Telegram application not initialized, skipping command polling")
    
    async def send_telegram_message(self, message: str):
        """Send message to Telegram group - OLD CR7 FORMAT"""
        try:
            await self.telegram_bot.send_message(
                chat_id=self.telegram_group_id,
                text=message,
                parse_mode='HTML'
            )
            logger.info("Telegram message sent successfully")
        except TelegramError as e:
            logger.error(f"Failed to send Telegram message: {e}")

    async def send_to_both_groups(self, message: str):
        """Send message to either main group or private group based on USE_PRIVATE_GROUP flag"""
        max_retries = 2
        retry_delay = 1
        
        for attempt in range(max_retries):
            try:
                if self.use_private_group and self.telegram_private_group_id:
                    # Send to private group only
                    await asyncio.wait_for(
                        self.telegram_bot.send_message(
                            chat_id=self.telegram_private_group_id,
                            text=message,
                            parse_mode='HTML'
                        ),
                        timeout=20  # 20 second timeout
                    )
                    logger.info("Message sent to private group successfully")
                else:
                    # Send to main group only
                    await asyncio.wait_for(
                        self.telegram_bot.send_message(
                            chat_id=self.telegram_group_id,
                            text=message,
                            parse_mode='HTML'
                        ),
                        timeout=20  # 20 second timeout
                    )
                    logger.info("Message sent to main group successfully")
                return True
                
            except asyncio.TimeoutError:
                group_type = "private group" if (self.use_private_group and self.telegram_private_group_id) else "main group"
                logger.warning(f"Timeout sending message to {group_type} (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    continue
            except TelegramError as e:
                group_type = "private group" if (self.use_private_group and self.telegram_private_group_id) else "main group"
                logger.warning(f"Telegram error sending message to {group_type} (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    continue
        
        # All retries failed
        group_type = "private group" if (self.use_private_group and self.telegram_private_group_id) else "main group"
        logger.error(f"Failed to send message to {group_type} after {max_retries} attempts")
        return False
    
    async def send_buy_alert_with_image(self, message: str):
        """Send buy alert with CR7 image and buy button to either main or private group based on USE_PRIVATE_GROUP flag"""
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                # Create inline keyboard with buy button
                keyboard = InlineKeyboardMarkup([
                    [InlineKeyboardButton("BUY $CR7", url=self.config.get("BUY_BUTTON_LINK", "https://cr7officialsol.com/"))]
                ])
                
                # Get image URL from config
                image_url = self.config.get("CR7_IMAGE_URL")
                
                # Determine which group to send to based on USE_PRIVATE_GROUP flag
                if self.use_private_group and self.telegram_private_group_id:
                    chat_id = self.telegram_private_group_id
                    group_name = "private group"
                else:
                    chat_id = self.telegram_group_id
                    group_name = "main group"
                
                try:
                    if image_url:
                        # Send photo with caption and keyboard (with timeout)
                        await asyncio.wait_for(
                            self.telegram_bot.send_photo(
                                chat_id=chat_id,
                                photo=image_url,
                                caption=message,
                                parse_mode='HTML',
                                reply_markup=keyboard
                            ),
                            timeout=30  # 30 second timeout
                        )
                    else:
                        # Fallback to text message with keyboard if no image
                        await asyncio.wait_for(
                            self.telegram_bot.send_message(
                                chat_id=chat_id,
                                text=message,
                                parse_mode='HTML',
                                reply_markup=keyboard
                            ),
                            timeout=30  # 30 second timeout
                        )
                    logger.info(f"Buy alert sent to {group_name} successfully")
                    return True  # Success, exit retry loop
                    
                except asyncio.TimeoutError:
                    logger.warning(f"Timeout sending buy alert to {group_name} (attempt {attempt + 1}/{max_retries})")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay)
                        continue
                except TelegramError as e:
                    logger.warning(f"Telegram error sending buy alert to {group_name} (attempt {attempt + 1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay)
                        continue
                
            except Exception as e:
                logger.warning(f"General error sending buy alert (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                    continue
        
        # All retries failed, try simple fallback without image
        logger.error("All retries failed for buy alert, trying simple message fallback")
        try:
            # Try simple text message without image
            simple_message = message + "\n\n🛒 <a href='" + self.config.get("BUY_BUTTON_LINK", "https://cr7officialsol.com/") + "'>BUY $CR7</a>"
            await self.send_to_both_groups(simple_message)
            return True
        except Exception as e:
            logger.error(f"Fallback message also failed: {e}")
            return False

    async def send_contest_progress_manually(self):
        """Send contest progress message manually (for testing)"""
        try:
            # Get contest progress and countdown
            progress = self.get_contest_progress()
            countdown = self.get_contest_countdown()
            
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
            await self.send_telegram_message(message)
            logger.info("Contest progress message sent manually")
            
        except Exception as e:
            logger.error(f"Failed to send contest progress manually: {e}")

    async def handle_contest_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /contest command - send current contest progress"""
        try:
            # Get contest progress and countdown
            progress = self.get_contest_progress()
            countdown = self.get_contest_countdown()
            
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
            
            logger.info(f"Contest command handled for user {update.effective_user.id}")
            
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
    
    def get_contest_progress(self):
        """Calculate contest progress from ALL processed transactions"""
        try:
            # Calculate total SOL spent from all seen transactions
            total_spent = 0.0
            
            # If we have stored progress, use it as base
            if hasattr(self, '_processed_contest_sol'):
                total_spent = self._processed_contest_sol
            else:
                # Initialize if not exists
                self._processed_contest_sol = 0.0
                total_spent = 0.0
            
            # For accuracy, we should track individual transaction amounts
            # For now, use the stored total which gets updated with each new transaction
            progress_percentage = min((total_spent / self.contest_target_sol) * 100, 100.0)
            
            return {
                "total_spent": total_spent,
                "target": self.contest_target_sol,
                "percentage": progress_percentage
            }
        except Exception as e:
            logger.error(f"Error calculating contest progress: {e}")
            return {
                "total_spent": 0.0,
                "target": self.contest_target_sol,
                "percentage": 0.0
            }
    
    def get_contest_countdown(self):
        """Get contest countdown timer"""
        try:
            import datetime
            
            # Parse contest end date
            end_date = datetime.datetime.strptime(self.contest_end_date, "%Y-%m-%d %H:%M:%S")
            end_date = end_date.replace(tzinfo=datetime.timezone.utc)
            
            # Current time in UTC
            now = datetime.datetime.now(datetime.timezone.utc)
            
            if now >= end_date:
                return {"ended": True}
            
            time_left = end_date - now
            days = time_left.days
            hours = time_left.seconds // 3600
            minutes = (time_left.seconds % 3600) // 60
            seconds = time_left.seconds % 60
            
            return {
                "ended": False,
                "days": days,
                "hours": hours,
                "minutes": minutes,
                "seconds": seconds
            }
        except Exception as e:
            logger.error(f"Error calculating contest countdown: {e}")
            return {
                "ended": False,
                "days": 0,
                "hours": 0,
                "minutes": 0,
                "seconds": 0
            }
    
    def get_progress_bar(self, percentage: float, length: int = 10) -> str:
        """Create visual progress bar"""
        filled = int((percentage / 100) * length)
        empty = length - filled
        return "🟧" * filled + "◻️" * empty
    
    def update_contest_progress(self, sol_amount: float):
        """Update contest progress with new successful transaction and save to database"""
        if not hasattr(self, '_processed_contest_sol'):
            self._processed_contest_sol = 0.0
        
        # Store previous value for logging
        previous_total = self._processed_contest_sol
        
        # Add the SOL amount from successful transaction
        self._processed_contest_sol += sol_amount
        
        logger.info(f"🔄 Updating contest progress: {previous_total:.6f} + {sol_amount:.6f} = {self._processed_contest_sol:.6f} SOL")
        
        # Save immediately to database/storage
        try:
            if POSTGRESQL_AVAILABLE:
                save_contest_progress(self._processed_contest_sol)
                logger.info(f"💾 Contest progress updated: +{sol_amount:.6f} SOL → Total: {self._processed_contest_sol:.6f} SOL (saved to database)")
            else:
                # Fallback to file storage
                contest_data = {"total_spent": self._processed_contest_sol}
                save_json_file('contest_progress.json', contest_data)
                logger.info(f"💾 Contest progress updated: +{sol_amount:.6f} SOL → Total: {self._processed_contest_sol:.6f} SOL (saved to file)")
        except Exception as e:
            logger.error(f"❌ Failed to save contest progress: {e}")
    
    def set_contest_progress(self, total_sol: float):
        """Manually set contest progress total and save to database"""
        self._processed_contest_sol = total_sol
        
        # Save to database/storage
        try:
            if POSTGRESQL_AVAILABLE:
                save_contest_progress(self._processed_contest_sol)
                logger.info(f"Contest progress manually set to {total_sol:.6f} SOL (saved to database)")
            else:
                # Fallback to file storage
                contest_data = {"total_spent": self._processed_contest_sol}
                save_json_file('contest_progress.json', contest_data)
                logger.info(f"Contest progress manually set to {total_sol:.6f} SOL (saved to file)")
        except Exception as e:
            logger.error(f"❌ Failed to save contest progress: {e}")
    
    def get_sol_price_usd(self) -> float:
        """Get current SOL price in USD from CoinGecko API with caching"""
        try:
            import time
            current_time = time.time()
            
            # Return cached price if still valid
            if (self._sol_price_cache is not None and 
                current_time - self._sol_price_cache_time < self._sol_price_cache_duration):
                return self._sol_price_cache
            
            # CoinGecko API for SOL price
            url = "https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd"
            response = requests.get(url, timeout=5)  # Reduced timeout
            
            if response.status_code == 200:
                data = response.json()
                sol_price = data.get("solana", {}).get("usd", 0.0)
                
                # Cache the price
                self._sol_price_cache = float(sol_price)
                self._sol_price_cache_time = current_time
                
                logger.info(f"SOL price fetched: ${sol_price}")
                return self._sol_price_cache
            else:
                logger.warning(f"Failed to fetch SOL price: HTTP {response.status_code}")
                return self._sol_price_cache or 200.0  # Fallback price
                
        except Exception as e:
            logger.error(f"Error fetching SOL price: {e}")
            return 0.0
    
    def get_contest_message(self):
        """Generate contest progress message (for /contest command)"""
        try:
            # Get contest progress and countdown
            progress = self.get_contest_progress()
            countdown = self.get_contest_countdown()
            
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
            logger.error(f"❌ Failed to generate contest message: {e}")
            return "Sorry, there was an error getting contest information."
    
    def send_contest_message(self, chat_id, text):
        """Send contest message via Telegram Bot API"""
        try:
            url = f"https://api.telegram.org/bot{self.config['TELEGRAM_BOT_TOKEN']}/sendMessage"
            
            payload = {
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML"
            }
            
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                logger.info("✅ Contest response sent successfully")
                return True
            else:
                logger.warning(f"❌ Failed to send contest response: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Failed to send Telegram message: {e}")
            return False
    
    def get_telegram_updates(self):
        """Get updates from Telegram"""
        try:
            url = f"https://api.telegram.org/bot{self.config['TELEGRAM_BOT_TOKEN']}/getUpdates"
            params = {
                "offset": self.last_update_id + 1,
                "timeout": 2  # Short timeout to not block monitoring
            }
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                
                if data["ok"] and data["result"]:
                    return data["result"]
            
            return []
            
        except Exception as e:
            logger.debug(f"Failed to get Telegram updates: {e}")  # Use debug to avoid spam
            return []
    
    def process_contest_commands(self):
        """Process incoming /contest commands"""
        try:
            updates = self.get_telegram_updates()
            
            for update in updates:
                # Update the offset
                self.last_update_id = max(self.last_update_id, update.get("update_id", 0))
                
                # Check if it's a message with text
                if "message" in update:
                    message = update["message"]
                    
                    if "text" in message and message["text"].strip() == "/contest":
                        chat_id = message["chat"]["id"]
                        user_info = f"{message.get('from', {}).get('username', 'unknown')}"
                        
                        logger.info(f"📨 Contest command received from @{user_info} in chat {chat_id}")
                        
                        # Generate and send contest message
                        contest_message = self.get_contest_message()
                        self.send_contest_message(chat_id, contest_message)
                        
        except Exception as e:
            logger.debug(f"Error processing contest commands: {e}")  # Use debug to avoid spam
    
    def check_rpc_health(self) -> bool:
        """Check if RPC connection is healthy"""
        try:
            # Simple health check - get latest blockhash
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getLatestBlockhash",
                "params": []
            }
            
            response = requests.post(self.rpc_url, json=payload, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                if "result" in data and data["result"]:
                    logger.debug("✅ RPC health check passed")
                    return True
                else:
                    logger.warning(f"❌ RPC health check failed: {data}")
                    return False
            else:
                logger.warning(f"❌ RPC health check failed: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            logger.warning(f"❌ RPC health check failed: {e}")
            return False
    
    def get_recent_transactions(self, limit: int = 30):
        """Get recent SOL transactions for the receiver wallet with rate limiting and retry logic"""
        max_retries = 3
        retry_delay = 1  # seconds
        
        for attempt in range(max_retries):
            try:
                # Monitor the receiver wallet for incoming SOL transactions
                monitor_address = self.receiver_wallet if self.receiver_wallet else self.admin_wallet.pubkey() if self.admin_wallet else self.token_mint
                
                payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getSignaturesForAddress",
                    "params": [
                        str(monitor_address),
                        {
                            "limit": limit
                        }
                    ]
                }
                
                response = requests.post(self.rpc_url, json=payload, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    if "result" in data:
                        if attempt > 0:
                            logger.info(f"✅ Transaction fetch succeeded on attempt {attempt + 1}")
                        return data["result"]
                    else:
                        if attempt < max_retries - 1:
                            logger.warning(f"RPC error on attempt {attempt + 1}: {data.get('error', 'Unknown error')} - retrying...")
                            time.sleep(retry_delay)
                            retry_delay *= 1.5
                            continue
                        else:
                            logger.error(f"RPC error after all retries: {data}")
                            return []
                elif response.status_code == 429:
                    logger.warning(f"Rate limited (429) on attempt {attempt + 1}. Waiting {self.rate_limit_delay} seconds...")
                    time.sleep(self.rate_limit_delay)
                    if attempt < max_retries - 1:
                        continue
                    return []
                else:
                    if attempt < max_retries - 1:
                        logger.warning(f"HTTP error {response.status_code} on attempt {attempt + 1} - retrying...")
                        time.sleep(retry_delay)
                        retry_delay *= 1.5
                        continue
                    else:
                        logger.error(f"HTTP error after all retries: {response.status_code}")
                        return []
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Failed to get transactions on attempt {attempt + 1}: {e} - retrying...")
                    time.sleep(retry_delay)
                    retry_delay *= 1.5
                else:
                    logger.error(f"Failed to get transactions after {max_retries} attempts: {e}")
                    return []
        
        return []
    
    def get_transaction_details_raw(self, signature: str):
        """Get detailed transaction information with rate limiting and retry logic"""
        max_retries = 3
        retry_delay = 1  # seconds
        
        for attempt in range(max_retries):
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
                
                response = requests.post(self.rpc_url, json=payload, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    if "result" in data:
                        if attempt > 0:
                            logger.info(f"✅ Transaction details fetch succeeded on attempt {attempt + 1} for {signature[:8]}...")
                        return data["result"]
                    else:
                        if attempt < max_retries - 1:
                            logger.warning(f"Transaction error on attempt {attempt + 1} for {signature[:8]}...: {data.get('error', 'Unknown error')} - retrying...")
                            time.sleep(retry_delay)
                            retry_delay *= 1.5
                            continue
                        else:
                            logger.error(f"Transaction error after all retries for {signature[:8]}...: {data}")
                            return None
                elif response.status_code == 429:
                    logger.warning(f"Rate limited (429) for transaction {signature[:8]}... on attempt {attempt + 1}")
                    time.sleep(self.rate_limit_delay)
                    if attempt < max_retries - 1:
                        continue
                    return None
                else:
                    if attempt < max_retries - 1:
                        logger.warning(f"HTTP error {response.status_code} for transaction {signature[:8]}... on attempt {attempt + 1} - retrying...")
                        time.sleep(retry_delay)
                        retry_delay *= 1.5
                        continue
                    else:
                        logger.error(f"HTTP error after all retries for {signature[:8]}...: {response.status_code}")
                        return None
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"Failed to get transaction details for {signature[:8]}... on attempt {attempt + 1}: {e} - retrying...")
                    time.sleep(retry_delay)
                    retry_delay *= 1.5
                else:
                    logger.error(f"Failed to get transaction details for {signature[:8]}... after {max_retries} attempts: {e}")
                    return None
        
        return None
    
    def analyze_transaction(self, tx_data):
        """Analyze transaction to detect SOL payments to receiver wallet"""
        try:
            logger.info(f"🔍 analyze_transaction: Starting analysis with tx_data keys: {list(tx_data.keys()) if tx_data else 'None'}")
            
            if not tx_data:
                logger.info(f"🔍 analyze_transaction: No tx_data provided")
                return None
            
            # Get transaction message
            transaction = tx_data.get("transaction", {})
            message = transaction.get("message", {})
            account_keys = message.get("accountKeys", [])
            
            logger.info(f"🔍 analyze_transaction: Found {len(account_keys)} account keys")
            
            if not account_keys:
                logger.info(f"🔍 analyze_transaction: No account keys found")
                return None
            
            # Get pre and post balances
            meta = tx_data.get("meta", {})
            pre_balances = meta.get("preBalances", [])
            post_balances = meta.get("postBalances", [])
            
            logger.info(f"🔍 analyze_transaction: pre_balances={len(pre_balances)}, post_balances={len(post_balances)}")
            
            if len(pre_balances) == 0 or len(post_balances) == 0:
                logger.info(f"🔍 analyze_transaction: No balance data")
                return None
            
            # Find the receiver wallet in account keys and check for SOL increase
            receiver_address = self.receiver_wallet if self.receiver_wallet else (str(self.admin_wallet.pubkey()) if self.admin_wallet else "")
            
            logger.info(f"🔍 analyze_transaction: receiver_address='{receiver_address}' (self.receiver_wallet='{self.receiver_wallet}')")
            
            if not receiver_address:
                logger.warning("No receiver wallet configured")
                return None
            
            # Find receiver wallet index in account keys
            receiver_index = -1
            for i, account in enumerate(account_keys):
                if account == receiver_address:
                    receiver_index = i
                    break
            
            if receiver_index == -1:
                # Receiver wallet not involved in this transaction
                logger.info(f"🔍 Transaction analysis: Receiver wallet {receiver_address[:8]}... not found in transaction")
                return None
            
            # Check if receiver wallet received SOL
            if receiver_index < len(pre_balances) and receiver_index < len(post_balances):
                pre_balance = pre_balances[receiver_index] / 1e9  # Convert lamports to SOL
                post_balance = post_balances[receiver_index] / 1e9
                sol_received = post_balance - pre_balance
                
                logger.info(f"🔍 Transaction analysis: Receiver balance change: {pre_balance:.9f} → {post_balance:.9f} SOL (received: {sol_received:.9f} SOL)")
                
                if sol_received > 0:
                    # First, find the sender (who sent the SOL) - needed for both valid and dust transactions
                    sender_address = None
                    
                    # Look for the account that lost SOL (sender)
                    for i, (pre_bal, post_bal) in enumerate(zip(pre_balances, post_balances)):
                        if i != receiver_index:  # Skip receiver
                            sol_change = (post_bal - pre_bal) / 1e9
                            if sol_change < -self.min_payment_sol:  # Lost significant SOL (using config minimum)
                                sender_address = account_keys[i]
                                break
                    
                    if not sender_address:
                        # Fallback: use first account as sender
                        sender_address = account_keys[0]
                    
                    # Check minimum payment amount to filter out dust transactions
                    if sol_received < self.min_payment_sol:
                        logger.info(f"Payment too small: {sol_received} SOL < {self.min_payment_sol} SOL minimum - ignoring dust transaction")
                        return {
                            "is_payment": False,
                            "transaction_type": "DUST_FILTERED",
                            "sol_received": sol_received,
                            "sender": sender_address,
                            "receiver": receiver_address
                        }
                    
                    # Get real SOL price from API
                    sol_price = self.get_sol_price_usd()
                    if sol_price > 0:
                        usd_value = sol_received * sol_price
                    else:
                        usd_value = sol_received * 100  # Fallback: Assuming 1 SOL = $100
                    
                    logger.info(f"SOL Payment detected: {sol_received} SOL from {sender_address} to {receiver_address}")
                    
                    return {
                        "sender": sender_address,
                        "receiver": receiver_address,
                        "sol_received": sol_received,
                        "usd_value": usd_value,
                        "is_payment": True,
                        "transaction_type": "SOL_PAYMENT"
                    }
                else:
                    logger.info(f"🔍 Transaction analysis: No SOL received by receiver wallet (balance change: {sol_received:.9f} SOL)")
            else:
                logger.info(f"🔍 Transaction analysis: Invalid balance data - receiver_index: {receiver_index}, pre_balances: {len(pre_balances)}, post_balances: {len(post_balances)}")
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to analyze transaction: {e}")
            return None
    
    def format_address(self, address: str):
        """Format address professionally"""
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
        """Calculate token distribution based on new pricing and bonus system"""
        try:
            # Base tokens: 1 SOL = 7000 CR7 tokens
            base_tokens = sol_amount * self.token_price_per_sol
            
            # Calculate bonus percentage based on SOL amount
            bonus_percentage = 0.0
            
            if sol_amount >= self.bonus_tier_2_sol:
                # 5+ SOL gets 35% bonus
                bonus_percentage = self.bonus_tier_2_percentage
                bonus_tier = "TIER 2 (35%)"
            elif sol_amount >= self.bonus_tier_1_sol:
                # 1+ SOL gets 10% bonus
                bonus_percentage = self.bonus_tier_1_percentage
                bonus_tier = "TIER 1 (10%)"
            else:
                # Less than 1 SOL gets no bonus
                bonus_tier = "NO BONUS"
            
            # Calculate bonus tokens
            bonus_tokens = base_tokens * bonus_percentage
            
            # Total tokens to send
            total_tokens = base_tokens + bonus_tokens
            
            # Round to nearest integer
            total_tokens = int(round(total_tokens))
            
            logger.info(f"Token calculation: {sol_amount} SOL -> {base_tokens:.0f} base + {bonus_tokens:.0f} bonus = {total_tokens} total ({bonus_tier})")
            
            return total_tokens, bonus_percentage, bonus_tier
            
        except Exception as e:
            logger.error(f"Failed to calculate token distribution: {e}")
            return int(sol_amount * self.token_price_per_sol), 0.0, "ERROR"
    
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
    
    async def send_buy_alert(self, user_address: str, amount_sol: float, usd_value: float, tokens_to_distribute: int, airdrop_amount: int, signature: str = "", token_amount: float = 0):
        """Send real-time buy alert with automatic token distribution info"""
        try:
            # Update statistics
            self.update_stats(amount_sol, tokens_to_distribute, airdrop_amount > 0)
            self.reset_daily_stats()
            
            # Format data
            formatted_address = self.format_address(user_address)
            buy_rank = self.get_buy_rank(amount_sol)
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            # Create professional buy alert message - NEW FORMAT TO MATCH IMAGE
            message = f"🐐 New ${self.token_symbol} Buy\n\n"
            message += f"⚽️⚽️⚽️⚽️⚽️⚽️\n\n"
            message += f"• 💰 Spent: {amount_sol:.1f} SOL\n"
            # Display real token amount if available, otherwise estimate
            if token_amount > 0:
                message += f"• 🎁 Bought: {int(token_amount):,} ${self.token_symbol}\n"
            else:
                message += f"• 🎁 Bought: {int(amount_sol * 20000):,} ${self.token_symbol}\n"
            message += f"• 🔗 <a href='https://solscan.io/tx/{signature}'>Signature</a> | 👛 <a href='https://solscan.io/account/{user_address}'>Wallet</a>\n\n"
            
            # Update contest progress
            self.update_contest_progress(amount_sol)
            
            # Add contest information only if enabled
            if self.enable_contest:
                # Get contest progress and countdown
                progress = self.get_contest_progress()
                countdown = self.get_contest_countdown()
                
                # Add contest progress section
                message += f"🏆 Contest Progress\n"
                message += f"• Total Spent: {progress['total_spent']:.1f} / {progress['target']:.0f} SOL\n"
                progress_bar = self.get_progress_bar(progress['percentage'])
                message += f"• {progress_bar} {progress['percentage']:.2f}%\n\n"
                
                # Add contest countdown
                if countdown["ended"]:
                    message += f"⏳ Contest Ended"
                else:
                    message += f"⏳ Contest Ends In : {countdown['days']}d {countdown['hours']}h {countdown['minutes']}m {countdown['seconds']}s"
            
            # Send message - NEW CR7 FORMAT WITH IMAGE AND BUTTON
            await self.send_buy_alert_with_image(message)
            logger.info(f"Real-time buy alert sent: {amount_sol} SOL from {formatted_address}, {tokens_to_distribute} tokens distributed, {airdrop_amount} airdrop")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send buy alert: {e}")
            return False
    
    async def send_payment_alert(self, sender_address: str, receiver_address: str, amount_sol: float, usd_value: float, tokens_to_distribute: int, airdrop_amount: int, bonus_tier: str, signature: str = ""):
        """Send real-time SOL payment alert with automatic token distribution info"""
        try:
            # Update statistics
            self.update_stats(amount_sol, tokens_to_distribute, airdrop_amount > 0)
            self.reset_daily_stats()
            
            # Update contest progress - THIS WAS MISSING!
            self.update_contest_progress(amount_sol)
            
            # Format data
            formatted_sender = self.format_address(sender_address)
            formatted_receiver = self.format_address(receiver_address)
            buy_rank = self.get_buy_rank(amount_sol)
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            # Create simplified payment alert message - EXACT FORMAT AS REQUESTED
            message = f"🐐 New $CR7 Buy\n\n"
            
            # Calculate number of emojis based on SOL amount (1 emoji per 0.10 SOL)
            emoji_count = max(1, int(amount_sol / 0.0999999999999993))  # At least 1 emoji, 1 per 0.10 SOL
            emoji_string = "<tg-emoji emoji-id='5897893002612841113'>⚽</tg-emoji>" * emoji_count
            message += f"{emoji_string}\n\n"
            
            message += f"• 💰 Spent: {amount_sol:.1f} SOL\n"
            message += f"• 🎁 Bought: {tokens_to_distribute:,} $CR7\n"
            
            # Add transaction and wallet links
            if signature:
                message += f"• <a href='https://solscan.io/tx/{signature}'>🔗 Signature</a> | <a href='https://solscan.io/account/{sender_address}'>👛 Wallet</a>\n\n"
            else:
                message += f"• <a href='https://solscan.io/account/{sender_address}'>👛 Wallet</a>\n\n"
            
            # Add bonus information if applicable
            if bonus_tier != "NO BONUS":
                if "TIER 2" in bonus_tier:
                    message += f"⭐ <b>WHALE BONUS APPLIED!</b> +35% extra tokens!\n\n"
                elif "TIER 1" in bonus_tier:
                    message += f"⭐ <b>BONUS APPLIED!</b> +10% extra tokens!\n\n"
            
            # Add contest progress bar only if enabled
            if self.enable_contest:
                try:
                    contest_target = self.config.get('CONTEST_TARGET_SOL', 0.5)
                    contest_end_date = self.config.get('CONTEST_END_DATE', '2025-09-19 23:59:59')
                    current_progress = getattr(self, '_processed_contest_sol', 0.0)
                    
                    # Ensure contest_target is not zero to avoid division by zero
                    if contest_target <= 0:
                        contest_target = 0.5  # Default fallback
                    
                    progress_percentage = min((current_progress / contest_target) * 100, 100)
                    
                    # Parse contest end date and calculate time remaining
                    try:
                        end_datetime = datetime.strptime(contest_end_date, '%Y-%m-%d %H:%M:%S')
                        now = datetime.now()
                        time_remaining = end_datetime - now
                        
                        if time_remaining.total_seconds() > 0:
                            days = time_remaining.days
                            hours, remainder = divmod(time_remaining.seconds, 3600)
                            minutes, seconds = divmod(remainder, 60)
                            time_str = f"{days}d {hours}h {minutes}m {seconds}s"
                        else:
                            time_str = "Contest Ended"
                    except:
                        time_str = "Check config"
                    
                    # Create progress bar with yellow filled and white empty
                    filled_blocks = int((progress_percentage / 100) * 10)
                    empty_blocks = 10 - filled_blocks
                    progress_bar = "🟨" * filled_blocks + "◻️" * empty_blocks

                    message += f"🏆 Contest Progress\n"
                    message += f"• Total Spent: {current_progress:.1f} / {contest_target:.1f} SOL\n"
                    message += f"• {progress_bar} {progress_percentage:.2f}%\n\n"
                    message += f"⏳ Contest Ends In : {time_str}"
                except Exception as contest_error:
                    logger.debug(f"Contest progress display error: {contest_error}")
            
            # Add airdrop info if applicable
            if airdrop_amount > 0:
                message += f"� <b>BONUS AIRDROP INCLUDED!</b>\n"
                message += f"Extra {airdrop_amount:,} $CR7 tokens sent!\n\n"
            

            # Send message with CR7 image and buy button
            await self.send_buy_alert_with_image(message)
            logger.info(f"SOL payment alert sent: {amount_sol} SOL from {formatted_sender}, {tokens_to_distribute} tokens distributed, {airdrop_amount} airdrop, {bonus_tier}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send payment alert: {e}")
            return False
    
    async def send_buy_guide(self):
        """Send comprehensive buy guide for group users"""
        try:
            message = f"🦅 <b>Official $CR7 Coin</b>\n"
            message += f"<i>Be DeFiant</i>\n\n"
            message += f"🛒 <b>HOW TO BUY <a href='https://solscan.io/token/{self.token_mint}'>{self.token_symbol}</a> TOKEN</b>\n\n"
            message += f"🦅🦅🦅🦅🦅\n\n"
            message += f"🪙 <b>Token Information:</b>\n"
            message += f"• Symbol: ${self.token_symbol}\n"
            message += f"• Contract: <code>{self.token_mint}</code>\n"
            message += f"• Network: Solana\n\n"
            
            message += f"📱 <b>Step-by-Step Guide:</b>\n"
            message += f"1️⃣ <b>Connect Wallet:</b>\n"
            message += f"   • Install Phantom, Solflare, or Backpack wallet\n"
            message += f"   • Add SOL to your wallet\n\n"
            
            message += f"2️⃣ <b>Go to DEX:</b>\n"
            message += f"   • <a href='https://raydium.io/swap/'>Raydium DEX</a> (Recommended)\n"
            message += f"   • <a href='https://jup.ag/'>Jupiter</a> (Best rates)\n"
            message += f"   • <a href='https://www.orca.so/'>Orca</a> (User-friendly)\n\n"
            
            message += f"3️⃣ <b>Buy Token:</b>\n"
            message += f"   • Connect your wallet\n"
            message += f"   • Paste token address: <code>{self.token_mint}</code>\n"
            message += f"   • Enter amount to buy\n"
            message += f"   • Confirm transaction\n\n"
            
            message += f"🎁 <b>BONUS FEATURES:</b>\n"
            message += f"• First-time buyers get {self.airdrop_amount:,} token airdrop\n"
            message += f"• Automatic {self.distribution_ratio * 100}% token distribution\n"
            message += f"• Real-time buy alerts in this group\n"
            message += f"• Professional monitoring 24/7\n\n"
            
            message += f"⚠️ <b>IMPORTANT:</b>\n"
            message += f"• Always verify token address\n"
            message += f"• Start with small amounts\n"
            message += f"• Keep some SOL for transaction fees\n"
            message += f"• Never share your private keys\n\n"
            
            message += f"🚨 <b>NEED HELP?</b>\n"
            message += f"• Ask in this group\n"
            message += f"• Check transaction on <a href='https://solscan.io/token/{self.token_mint}'>Solscan</a>\n"
            message += f"• Monitor real-time alerts here\n\n"
            
            # Send buy guide - OLD CR7 FORMAT
            await self.send_telegram_message(message)
            logger.info("Buy guide sent to group")
        except Exception as e:
            logger.error(f"Failed to send buy guide: {e}")
    
    async def send_daily_summary(self):
        """Send daily summary with real-time stats"""
        try:
            if self.daily_buys > 0:
                message = f"🦅 <b>Official $CR7 Coin</b>\n"
                message += f"<i>Be DeFiant</i>\n\n"
                message += f"📊 <b>DAILY REAL-TIME SUMMARY</b>\n\n"
                message += f"🦅🦅🦅🦅🦅\n\n"
                message += f"🪙 Token: ${self.token_symbol}\n"
                message += f"📅 Date: {datetime.now().strftime('%Y-%m-%d')}\n\n"
                message += f"📈 <b>Today's Real-Time Activity:</b>\n"
                message += f"• Total Buys: {self.daily_buys}\n"
                message += f"• Total Volume: {self.daily_volume:.2f} SOL\n"
                message += f"• Total Distributed: {self.daily_distributed:,} tokens\n"
                message += f"• Total Airdrops: {self.daily_airdrops}\n"
                message += f"• Average Buy: {self.daily_volume/self.daily_buys:.2f} SOL\n"
                message += f"• Average Distribution: {self.daily_distributed/self.daily_buys:.0f} tokens\n"
                message += f"• Airdrop Rate: {(self.daily_airdrops/self.daily_buys*100):.1f}%\n\n"
                message += f"🏆 <b>All-Time Real-Time Stats:</b>\n"
                message += f"• Total Buys: {self.total_buys}\n"
                message += f"• Total Volume: {self.total_volume:.2f} SOL\n"
                message += f"• Total Distributed: {self.total_distributed:,} tokens\n"
                message += f"• Total Airdrops: {self.total_airdrops}\n\n"
                # Add presale countdown to daily summary
                countdown = self.get_presale_countdown()
                if countdown["ended"]:
                    message += f"⏰ <b>Presale Status:</b>\n"
                    message += f"🔴 <b>PRESALE ENDED</b>\n\n"
                else:
                    message += f"⏰ <b>Presale Ends In:</b>\n"
                    message += f"📅 <b>{countdown['days']} days</b>\n"
                    message += f"🕐 <b>{countdown['hours']} hours</b>\n"
                    message += f"⏱️ <b>{countdown['minutes']} minutes</b>\n\n"
                
                message += f"🛒 <b>Want to buy <a href='https://solscan.io/token/{self.token_mint}'>{self.token_symbol}</a>?</b>\n"
                message += f"• Go to: <a href='https://raydium.io/swap/'>Raydium DEX</a>\n"
                message += f"• Paste: <code>{self.token_mint}</code>\n"
                message += f"• Get {self.airdrop_amount:,} token airdrop!\n\n"
                
                # Send daily summary - OLD CR7 FORMAT
                await self.send_telegram_message(message)
                logger.info("Daily real-time summary sent")
        except Exception as e:
            logger.error(f"Failed to send daily summary: {e}")
    
    async def process_real_payment(self, signature: str):
        """Process a real SOL payment with automatic token distribution"""
        try:
            # Double-check: ensure this transaction hasn't been processed already
            if signature in self._seen_transactions_detailed:
                existing_status = self._seen_transactions_detailed[signature].get("status")
                if existing_status == "completed":
                    logger.warning(f"⚠️ Transaction {signature[:8]}... already completed - skipping duplicate processing")
                    return True
                elif existing_status == "filtered":
                    logger.warning(f"⚠️ Transaction {signature[:8]}... already filtered - skipping")
                    return "DUST_FILTERED"
            
            # Get transaction details (already analyzed)
            tx_data = self.get_transaction_details(signature)
            
            if not tx_data:
                logger.warning(f"❌ Could not get transaction details for {signature[:8]}...")
                return False
            
            # tx_data already contains analyzed information: sol_amount, sender, receiver, signature
            # No need to call analyze_transaction - it's already been analyzed!
            sol_price = self.get_sol_price_usd()
            analysis = {
                "is_payment": True,
                "sol_received": tx_data["sol_amount"],
                "sender": tx_data["sender"],
                "receiver": tx_data["receiver"],
                "signature": tx_data["signature"],
                "usd_value": tx_data["sol_amount"] * sol_price,
                "transaction_type": "SOL_PAYMENT"
            }
            
            # Check for dust filtering
            if analysis["sol_received"] < self.min_payment_sol:
                logger.info(f"🗑️ Dust transaction filtered: {analysis['sol_received']} SOL (minimum required: {self.min_payment_sol} SOL)")
                # Add transaction with filtered status
                self.add_transaction_record(
                    received_signature=signature,
                    sol_amount=analysis["sol_received"],
                    wallet_address=analysis["sender"],
                    status="filtered"
                )
                return "DUST_FILTERED"
                
            
            if analysis["is_payment"]:
                sender = analysis["sender"]
                receiver = analysis["receiver"]
                sol_received = analysis["sol_received"]
                usd_value = analysis["usd_value"]
                
                logger.info(f"SOL PAYMENT DETECTED: {sol_received} SOL from {sender} to {receiver}")
                
                # Calculate token distribution based on new pricing and bonus system
                tokens_to_distribute, bonus_percentage, bonus_tier = self.calculate_token_distribution(sol_received)
                
                # Check if user should get airdrop (admin configuration)
                airdrop_amount = 0
                should_get_airdrop = False
                if self.one_airdrop_per_user and self._airdrop_users is not None:
                    if sender not in self._airdrop_users:
                        should_get_airdrop = True
                        airdrop_amount = self.airdrop_amount
                        logger.info(f"FIRST-TIME USER AIRDROP: {airdrop_amount} tokens to {sender}")
                elif not self.one_airdrop_per_user:
                    should_get_airdrop = True
                    airdrop_amount = self.airdrop_amount
                    logger.info(f"REGULAR AIRDROP: {airdrop_amount} tokens to {sender}")
                
                # Perform automatic token transfer to sender (who sent the SOL)
                sender_signature = None
                failure_reason = "Unknown"
                
                if not self.admin_wallet:
                    failure_reason = "Admin wallet not configured"
                    logger.warning(f"❌ Cannot transfer tokens: {failure_reason}")
                elif not self.admin_token_account:
                    failure_reason = "Admin token account not found"
                    logger.warning(f"❌ Cannot transfer tokens: {failure_reason}")
                else:
                    # Transfer calculated tokens + airdrop to sender
                    total_transfer_amount = tokens_to_distribute + airdrop_amount
                    logger.info(f"🔄 Attempting to transfer {total_transfer_amount} tokens to {sender}")
                    
                    sender_signature = await self.transfer_tokens_to_buyer(sender, total_transfer_amount)
                    
                    if sender_signature:
                        logger.info(f"✅ AUTOMATIC TOKEN TRANSFER SUCCESSFUL: {total_transfer_amount} tokens sent to {sender}")
                        logger.info(f"✅ Send signature: {sender_signature}")
                        
                        # Only add user to airdrop list if transfer was successful
                        if should_get_airdrop and self.one_airdrop_per_user and self._airdrop_users is not None:
                            self._airdrop_users.add(sender)
                            logger.info(f"✅ User {sender} added to airdrop users list")
                        
                        # Add transaction record with completed status and sender signature proof
                        self.add_transaction_record(
                            received_signature=signature,
                            sol_amount=sol_received,
                            wallet_address=sender,
                            status="completed",
                            sender_signature=sender_signature
                        )
                        
                        # Send payment alert only after successful transfer with proof
                        await self.send_payment_alert(sender, receiver, sol_received, usd_value, tokens_to_distribute, airdrop_amount, bonus_tier, signature)
                        return True
                    else:
                        failure_reason = "Token transfer failed (possible insufficient balance or network error)"
                        logger.warning(f"❌ AUTOMATIC TOKEN TRANSFER FAILED: Could not send {total_transfer_amount} tokens to {sender} - {failure_reason}")
                        
                        # Add transaction record with retry status for failed transfer
                        self.add_transaction_record(
                            received_signature=signature,
                            sol_amount=sol_received,
                            wallet_address=sender,
                            status="retry_next_loop"
                        )
                        
                        # Don't add to airdrop users if transfer failed
                        airdrop_amount = 0  # Reset airdrop since it wasn't sent
                        logger.error(f"❌ Payment processing failed for {signature[:8]}... - Reason: {failure_reason} - Transaction will be retried")
                        return False
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to process SOL payment {signature}: {e}")
            # Add transaction record with retry status for any error
            try:
                tx_data = self.get_transaction_details(signature)
                if tx_data:
                    self.add_transaction_record(
                        received_signature=signature,
                        sol_amount=tx_data.get("sol_amount", 0.0),
                        wallet_address=tx_data.get("sender", "unknown"),
                        status="retry_next_loop"
                    )
            except:
                pass  # Don't fail if we can't add the record
            return False
    
    async def start_real_monitoring(self):
        """Start real-time monitoring with automatic token distribution"""
        try:
            logger.info("Starting Real-Time SOL Payment Monitor")
            
            # Startup message removed - only show purchase messages
            
            # Validate receiver wallet is configured
            if not self.config['RECEIVER_WALLET_ADDRESS']:
                logger.error("❌ RECEIVER_WALLET_ADDRESS not configured in config.json!")
                await self.send_telegram_message("❌ <b>Configuration Error</b>\n\nReceiver wallet address not configured. Please update config.json")
                return
            
            # Real-time monitoring loop
            last_summary_time = time.time()
            
            while self.monitoring_active:
                try:
                    # First, handle retry transactions and validation of completed transactions
                    logger.debug("🔄 Checking for retry transactions and validation needs...")
                    
                    # Process retry transactions (retry_next_loop status)
                    retry_success = await self.retry_failed_transactions()
                    
                    # Validate completed transactions without sender signatures
                    validation_success = await self.validate_completed_transactions()
                    
                    # Save data if any retries or validations were successful
                    if retry_success or validation_success:
                        self._save_persistent_data()
                        logger.info("💾 Persistent data saved after retry/validation operations")
                    
                    # Check RPC health before attempting to fetch transactions
                    if not self.check_rpc_health():
                        logger.warning("❌ RPC health check failed - waiting before retry...")
                        await asyncio.sleep(10)  # Wait 10 seconds before retrying
                        continue
                    
                    logger.info("Checking for new real-time transactions...")
                    
                    # Get recent transactions
                    transactions = self.get_recent_transactions(self.max_transactions_per_check)
                    
                    if transactions:
                        # Track consecutive rate limits for exponential backoff
                        consecutive_rate_limits = 0
                        
                        # Initialize counters
                        processed_count = 0
                        failed_count = 0
                        skipped_count = 0
                        filtered_count = 0
                        insufficient_balance_count = 0
                        rate_limited_count = 0
                        
                        # Filter out already seen transactions and filtered transactions BEFORE batching
                        unseen_transactions = []
                        for tx in transactions:
                            signature = tx.get("signature")
                            if not signature:
                                continue
                                
                            # Skip if signature already in seen transactions
                            if signature in self._seen_transactions:
                                continue
                                
                            # Skip if transaction has filtered status (never retry filtered transactions)
                            if signature in self._seen_transactions_detailed:
                                tx_status = self._seen_transactions_detailed[signature].get("status")
                                if tx_status == "filtered":
                                    logger.debug(f"🗑️ Skipping filtered transaction: {signature[:8]}...")
                                    continue
                            
                            unseen_transactions.append(tx)
                        
                        logger.info(f"📊 Transaction filtering: {len(transactions)} total → {len(unseen_transactions)} new (skipped {len(transactions) - len(unseen_transactions)} already seen)")
                        
                        if not unseen_transactions:
                            logger.info("📋 All transactions already processed - skipping batch processing")
                        else:
                            # Process transactions in smaller batches to avoid rate limits
                            batch_size = 10  # Process 10 transactions at a time
                            total_transactions = len(unseen_transactions)
                            
                            # Split unseen transactions into batches of 10
                            transaction_batches = [unseen_transactions[i:i + batch_size] for i in range(0, len(unseen_transactions), batch_size)]
                            
                            logger.info(f"📦 Processing {total_transactions} new transactions in {len(transaction_batches)} batches of {batch_size}")
                            
                            # Process each batch with a delay between batches
                            for batch_num, tx_batch in enumerate(transaction_batches, 1):
                                logger.info(f"🔄 Processing batch {batch_num}/{len(transaction_batches)} ({len(tx_batch)} transactions)")
                                
                                for tx in tx_batch:
                                    signature = tx.get("signature")
                                    
                                    # No need to check if seen since we already filtered them out
                                    logger.info(f"🔄 Processing transaction: {signature[:8]}...")
                                    
                                    # Pre-check if we have enough tokens before processing
                                    transaction_details = self.get_transaction_details(signature)
                                    
                                    if transaction_details:
                                        # Reset consecutive rate limits on successful call
                                        consecutive_rate_limits = 0
                                        
                                        sol_amount = transaction_details.get("sol_amount", 0.0)
                                        sender = transaction_details.get("sender")
                                        
                                        if sol_amount >= self.min_payment_sol:
                                            # Check if first-time user for airdrop calculation
                                            is_first_time = sender and sender not in self._airdrop_users
                                            
                                            # Calculate required tokens
                                            required_tokens = self.calculate_required_tokens(sol_amount, is_first_time)
                                            
                                            # Check current admin balance (refresh from blockchain)
                                            current_balance = self.get_admin_token_balance()
                                            
                                            if required_tokens > current_balance:
                                                logger.warning(f"❌ Insufficient tokens for {signature[:8]}... - Need {required_tokens:,}, have {current_balance:,}")
                                                insufficient_balance_count += 1
                                                continue
                                            else:
                                                logger.info(f"✅ Balance check passed: {required_tokens:,} tokens required, have {current_balance:,}")
                                                # Continue to process the transaction - balance will be updated after actual transfer
                                        else:
                                            # This is a dust transaction - save it to records and mark as seen
                                            self._seen_transactions.add(signature)
                                            
                                            # Save filtered transaction to detailed records
                                            self.add_transaction_record(
                                                received_signature=signature,
                                                sol_amount=sol_amount,
                                                wallet_address=sender if sender else "unknown",
                                                status="filtered"
                                            )
                                            
                                            # Save persistent data after recording filtered transaction
                                            self._save_persistent_data()
                                            
                                            filtered_count += 1
                                            logger.info(f"🗑️ Dust transaction filtered and saved: {signature[:8]}... ({sol_amount:.6f} SOL)")
                                            continue
                                    else:
                                        # Could not get transaction details, likely rate limited
                                        consecutive_rate_limits += 1
                                        rate_limited_count += 1
                                        failed_count += 1
                                        logger.warning(f"❌ Could not fetch details for {signature[:8]}...")
                                        
                                        # Exponential backoff for rate limiting
                                        backoff_delay = min(2 ** consecutive_rate_limits, 10)  # Max 10 seconds
                                        logger.info(f"⏳ Rate limit backoff: {backoff_delay}s (consecutive: {consecutive_rate_limits})")
                                        await asyncio.sleep(backoff_delay)
                                        
                                        # Circuit breaker: if too many consecutive rate limits, pause entire batch
                                        if consecutive_rate_limits >= 5:
                                            logger.warning("🚫 Too many consecutive rate limits - pausing batch processing")
                                            break
                                        
                                        continue
                                    
                                    # Mark as seen IMMEDIATELY to prevent duplicate processing
                                    self._seen_transactions.add(signature)
                                    
                                    # Process real SOL payment with automatic token distribution  
                                    payment_processed = await self.process_real_payment(signature)
                                    
                                    if payment_processed == "DUST_FILTERED":
                                        # This should not happen since we pre-filtered
                                        filtered_count += 1
                                    elif payment_processed:
                                        processed_count += 1
                                        # Save persistent data after successful processing
                                        self._save_persistent_data()
                                        logger.info(f"✅ Successfully processed transaction: {signature[:8]}...")
                                        
                                        # Add small delay between successful token transfers to prevent race conditions
                                        await asyncio.sleep(0.5)  # 500ms delay between transfers
                                    else:
                                        failed_count += 1
                                        logger.warning(f"❌ Failed to process transaction {signature[:8]}... - will retry on next check")
                                    
                                    # Minimal delay between transactions for speed
                                    await asyncio.sleep(self.rate_limit_delay)
                                
                                # Add delay between batches to prevent overwhelming the RPC
                                if batch_num < len(transaction_batches):
                                    logger.info(f"⏱️ Batch {batch_num} complete, waiting 10s before next batch...")
                                    await asyncio.sleep(10)  # 10 second delay between batches
                                
                                logger.info(f"✅ Batch {batch_num}/{len(transaction_batches)} completed")
                            
                            # Save persistent data after processing all successful transactions
                            if processed_count > 0 or filtered_count > 0:
                                self._save_persistent_data()
                            
                            # Summary log
                            logger.info(f"📊 All batches complete: ✅ {processed_count} processed, 🗑️ {filtered_count} filtered, ❌ {failed_count} failed, 💰 {insufficient_balance_count} insufficient balance, 🚫 {rate_limited_count} rate limited")
                    else:
                        logger.info("No new transactions to process")
                    
                    # Send daily summary every 24 hours - DISABLED
                    # current_time = time.time()
                    # if current_time - last_summary_time >= 86400:  # 24 hours
                    #     await self.send_daily_summary()
                    #     last_summary_time = current_time
                    
                    # Check for incoming contest commands (non-blocking)
                    try:
                        self.process_contest_commands()
                    except Exception as e:
                        logger.debug(f"Contest command check error: {e}")
                    
                    # Wait before next check (admin configurable)
                    await asyncio.sleep(self.check_interval)
                    
                except Exception as e:
                    logger.error(f"Error in real-time monitoring loop: {e}")
                    await asyncio.sleep(60)  # Wait longer on error
                
        except KeyboardInterrupt:
            logger.info("Real-time monitoring stopped by user")
        except Exception as e:
            logger.error(f"Real-time monitoring error: {e}")
            raise

async def main():
    """Main entry point"""
    try:
        bot = RealMonitoringBot()
        
        # Contest commands are now integrated into the main monitoring loop
        logger.info("✅ Contest commands integrated into main bot")
        logger.info("🚀 Starting monitoring with contest command support...")
            
        # Run the monitoring loop
        await bot.start_real_monitoring()
            
    except Exception as e:
        logger.error(f"Failed to start real-time monitoring: {e}")
        return 1
    return 0

if __name__ == "__main__":
    exit(asyncio.run(main()))
