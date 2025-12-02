#!/usr/bin/env python3
"""
Test script for enhanced transaction tracking system
Tests the new transaction status management, retry logic, and validation features
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock

# Configure logging for testing
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add current directory to path for importing
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from real_monitoring_bot import RealMonitoringBot
except ImportError as e:
    logger.error(f"Failed to import RealMonitoringBot: {e}")
    sys.exit(1)

class TransactionTrackingTest:
    def __init__(self):
        self.test_config = {
            "TELEGRAM_BOT_TOKEN": "test_token",
            "TELEGRAM_GROUP_ID": "-1001234567890",
            "TOKEN_MINT": "test_mint_address",
            "TOKEN_SYMBOL": "CR7",
            "SOLANA_RPC": "https://api.mainnet-beta.solana.com",
            "QUICKNODE_RPC": "https://api.mainnet-beta.solana.com",
            "RECEIVER_WALLET_ADDRESS": "test_receiver_wallet",
            "WALLET_PRIVATE_KEY": [1] * 32,  # Dummy private key for testing
            "MIN_PAYMENT_SOL": 0.001,
            "TOKEN_PRICE_PER_SOL": 7000,
            "AIRDROP_AMOUNT": 1000,
            "ALLOW_ONE_AIRDROP_PER_USER": True
        }
        
    async def setup_test_bot(self):
        """Setup a test bot instance with mocked dependencies"""
        try:
            # Create test config file
            with open('test_config.json', 'w') as f:
                json.dump(self.test_config, f, indent=2)
            
            # Initialize bot with test config
            bot = RealMonitoringBot('test_config.json')
            
            # Mock external dependencies
            bot.telegram_bot = Mock()
            bot.solana_client = Mock()
            bot.rpc_client = Mock()
            bot.admin_wallet = Mock()
            bot.admin_token_account = "test_token_account"
            
            # Mock the transfer method to return a signature
            async def mock_transfer(address, amount):
                return f"test_sender_signature_{address[:8]}_{amount}"
            
            bot.transfer_tokens_to_buyer = mock_transfer
            
            # Mock get_transaction_details to return test data
            def mock_get_transaction_details(signature):
                # Extract test data from signature for consistency
                if "dust" in signature:
                    return {
                        "sol_amount": 0.0001,  # Below minimum
                        "sender": "dust_sender_wallet",
                        "receiver": bot.receiver_wallet,
                        "signature": signature
                    }
                elif "large" in signature:
                    return {
                        "sol_amount": 5.0,
                        "sender": f"large_sender_{signature[:8]}",
                        "receiver": bot.receiver_wallet,
                        "signature": signature
                    }
                else:
                    return {
                        "sol_amount": 1.0,
                        "sender": f"sender_{signature[:8]}",
                        "receiver": bot.receiver_wallet,
                        "signature": signature
                    }
            
            bot.get_transaction_details = mock_get_transaction_details
            
            # Mock token balance check
            bot.get_admin_token_balance = lambda: 100000  # Plenty of tokens
            
            # Mock calculate methods
            bot.calculate_token_distribution = lambda sol: (sol * 7000, 0.1, "tier1")
            bot.calculate_required_tokens = lambda sol, first_time: sol * 7000 + (1000 if first_time else 0)
            
            # Mock telegram message sending
            async def mock_send_message(message):
                logger.info(f"📱 Mock Telegram: {message[:100]}...")
                return True
            
            bot.send_telegram_message = mock_send_message
            bot.send_payment_alert = AsyncMock()
            
            # Mock SOL price
            bot.get_sol_price_usd = lambda: 150.0
            
            logger.info("✅ Test bot setup complete")
            return bot
            
        except Exception as e:
            logger.error(f"❌ Failed to setup test bot: {e}")
            raise

    async def test_transaction_record_management(self, bot):
        """Test basic transaction record management"""
        logger.info("\n🧪 Testing transaction record management...")
        
        # Test 1: Add new transaction record
        success = bot.add_transaction_record(
            received_signature="test_sig_1",
            sol_amount=1.0,
            wallet_address="test_wallet_1",
            status="completed",
            sender_signature="proof_sig_1"
        )
        assert success, "Failed to add transaction record"
        logger.info("✅ Add transaction record: PASSED")
        
        # Test 2: Duplicate signature detection
        success = bot.add_transaction_record(
            received_signature="test_sig_1",  # Duplicate
            sol_amount=2.0,
            wallet_address="test_wallet_2",
            status="completed"
        )
        assert not success, "Should have rejected duplicate signature"
        logger.info("✅ Duplicate signature detection: PASSED")
        
        # Test 3: Update transaction status
        success = bot.update_transaction_status("test_sig_1", "completed", "new_proof_sig")
        assert success, "Failed to update transaction status"
        logger.info("✅ Update transaction status: PASSED")
        
        # Test 4: Get transactions by status
        completed = bot.get_transactions_by_status("completed")
        assert len(completed) == 1, f"Expected 1 completed transaction, got {len(completed)}"
        logger.info("✅ Get transactions by status: PASSED")
        
        logger.info("✅ Transaction record management tests: ALL PASSED")

    async def test_dust_filtering(self, bot):
        """Test dust transaction filtering"""
        logger.info("\n🧪 Testing dust transaction filtering...")
        
        # Process a dust transaction
        result = await bot.process_real_payment("dust_transaction_signature")
        
        assert result == "DUST_FILTERED", f"Expected DUST_FILTERED, got {result}"
        
        # Verify it was added with filtered status
        filtered_txs = bot.get_transactions_by_status("filtered")
        assert len(filtered_txs) >= 1, "Dust transaction should be marked as filtered"
        
        logger.info("✅ Dust filtering test: PASSED")

    async def test_successful_processing(self, bot):
        """Test successful transaction processing"""
        logger.info("\n🧪 Testing successful transaction processing...")
        
        # Process a valid transaction
        result = await bot.process_real_payment("valid_transaction_signature")
        
        assert result == True, f"Expected True for successful processing, got {result}"
        
        # Verify it was added with completed status and sender signature
        completed_txs = bot.get_transactions_by_status("completed")
        found_tx = None
        for sig, data in completed_txs.items():
            if sig == "valid_transaction_signature":
                found_tx = data
                break
        
        assert found_tx is not None, "Transaction should be in completed status"
        assert found_tx.get("sender_signature"), "Transaction should have sender signature proof"
        
        logger.info("✅ Successful processing test: PASSED")

    async def test_retry_mechanism(self, bot):
        """Test the retry mechanism for failed transactions"""
        logger.info("\n🧪 Testing retry mechanism...")
        
        # Add a transaction with retry status manually
        bot.add_transaction_record(
            received_signature="retry_test_signature",
            sol_amount=2.0,
            wallet_address="retry_test_wallet",
            status="retry_next_loop"
        )
        
        # Test retry mechanism
        retry_success = await bot.retry_failed_transactions()
        
        # Verify transaction was processed and status updated
        completed_txs = bot.get_transactions_by_status("completed")
        found_retry = None
        for sig, data in completed_txs.items():
            if sig == "retry_test_signature":
                found_retry = data
                break
        
        assert found_retry is not None, "Retry transaction should be completed"
        assert found_retry.get("sender_signature"), "Retry transaction should have sender signature proof"
        
        logger.info("✅ Retry mechanism test: PASSED")

    async def test_validation_mechanism(self, bot):
        """Test validation of completed transactions without proof"""
        logger.info("\n🧪 Testing validation mechanism...")
        
        # Add a completed transaction without sender signature
        bot.add_transaction_record(
            received_signature="validation_test_signature",
            sol_amount=1.5,
            wallet_address="validation_test_wallet",
            status="completed"
            # No sender_signature
        )
        
        # Test validation mechanism
        validation_success = await bot.validate_completed_transactions()
        
        # Verify transaction now has sender signature
        completed_txs = bot.get_transactions_by_status("completed")
        found_validation = None
        for sig, data in completed_txs.items():
            if sig == "validation_test_signature":
                found_validation = data
                break
        
        assert found_validation is not None, "Validation transaction should still be completed"
        assert found_validation.get("sender_signature"), "Validation should have added sender signature proof"
        
        logger.info("✅ Validation mechanism test: PASSED")

    async def test_data_persistence(self, bot):
        """Test data saving and loading"""
        logger.info("\n🧪 Testing data persistence...")
        
        # Save current data
        original_count = len(bot._seen_transactions_detailed)
        bot._save_persistent_data()
        
        # Clear data and reload
        bot._seen_transactions_detailed = {}
        bot._seen_transactions = set()
        bot._load_persistent_data()
        
        # Verify data was restored
        restored_count = len(bot._seen_transactions_detailed)
        assert restored_count == original_count, f"Expected {original_count} transactions after reload, got {restored_count}"
        
        logger.info("✅ Data persistence test: PASSED")

    async def cleanup(self):
        """Clean up test files"""
        try:
            if os.path.exists('test_config.json'):
                os.remove('test_config.json')
            if os.path.exists('seen_transactions.json'):
                # Backup original if it exists
                with open('seen_transactions.json', 'r') as f:
                    original_data = f.read()
                with open('seen_transactions_backup.json', 'w') as f:
                    f.write(original_data)
            logger.info("✅ Cleanup complete")
        except Exception as e:
            logger.warning(f"⚠️ Cleanup warning: {e}")

    async def run_all_tests(self):
        """Run all tests"""
        try:
            logger.info("🚀 Starting Enhanced Transaction Tracking Tests...")
            
            # Setup
            bot = await self.setup_test_bot()
            
            # Run tests
            await self.test_transaction_record_management(bot)
            await self.test_dust_filtering(bot)
            await self.test_successful_processing(bot)
            await self.test_retry_mechanism(bot)
            await self.test_validation_mechanism(bot)
            await self.test_data_persistence(bot)
            
            # Show final state
            logger.info(f"\n📊 Final Test Results:")
            logger.info(f"Total transactions: {len(bot._seen_transactions_detailed)}")
            for status in ["completed", "retry_next_loop", "filtered"]:
                count = len(bot.get_transactions_by_status(status))
                logger.info(f"{status}: {count}")
            
            logger.info("\n🎉 ALL TESTS PASSED! Enhanced transaction tracking is working correctly.")
            return True
            
        except Exception as e:
            logger.error(f"❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        finally:
            await self.cleanup()

async def main():
    """Main test function"""
    test = TransactionTrackingTest()
    success = await test.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)