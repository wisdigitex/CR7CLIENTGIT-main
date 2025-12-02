#!/usr/bin/env python3
"""
QuickNode Webhook Server for Real-time CR7 Token Bot
Handles incoming webhook notifications for Solana transactions
"""

import asyncio
import json
import logging
import threading
from datetime import datetime
from flask import Flask, request, jsonify
from real_monitoring_bot import RealMonitoringBot

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('webhook_server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Global bot instance
bot_instance = None

def setup_bot():
    """Initialize the bot instance"""
    global bot_instance
    try:
        bot_instance = RealMonitoringBot()
        logger.info("✅ CR7 Token Bot initialized for webhook mode")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to initialize bot: {e}")
        return False

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "CR7 Webhook Server",
        "bot_ready": bot_instance is not None
    })

@app.route('/webhook', methods=['POST'])
def handle_quicknode_webhook():
    """Handle incoming QuickNode webhook notifications"""
    try:
        # Verify bot is ready
        if not bot_instance:
            logger.error("❌ Bot not initialized")
            return jsonify({"error": "Bot not ready"}), 500
        
        # Get webhook data
        webhook_data = request.get_json()
        
        if not webhook_data:
            logger.warning("⚠️ Received empty webhook data")
            return jsonify({"error": "No data received"}), 400
        
        logger.info(f"📨 Received webhook notification: {len(webhook_data)} items")
        logger.debug(f"Webhook data: {json.dumps(webhook_data, indent=2)}")
        
        # Process webhook data
        processed_count = 0
        
        # Handle different QuickNode webhook formats
        if isinstance(webhook_data, list):
            # Array of notifications
            for notification in webhook_data:
                if process_notification(notification):
                    processed_count += 1
        elif isinstance(webhook_data, dict):
            # Single notification
            if process_notification(webhook_data):
                processed_count += 1
        
        logger.info(f"✅ Processed {processed_count} webhook notifications")
        
        return jsonify({
            "status": "success",
            "processed": processed_count,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error processing webhook: {e}")
        return jsonify({"error": str(e)}), 500

def process_notification(notification):
    """Process a single webhook notification"""
    try:
        # Extract transaction signature
        signature = None
        
        # Different ways QuickNode might send transaction data
        if 'signature' in notification:
            signature = notification['signature']
        elif 'transaction' in notification and 'signatures' in notification['transaction']:
            signature = notification['transaction']['signatures'][0]
        elif 'txHash' in notification:
            signature = notification['txHash']
        
        if not signature:
            logger.warning(f"⚠️ No signature found in notification: {notification}")
            return False
        
        logger.info(f"🔄 Processing webhook transaction: {signature[:8]}...")
        
        # Check if we've already seen this transaction
        if signature in bot_instance._seen_transactions:
            logger.info(f"⏭️ Transaction {signature[:8]}... already processed")
            return False
        
        # Process the transaction in a separate thread to avoid blocking the webhook
        thread = threading.Thread(target=process_transaction_async, args=(signature,))
        thread.daemon = True
        thread.start()
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error processing notification: {e}")
        return False

def process_transaction_async(signature):
    """Process transaction asynchronously"""
    try:
        # Create new event loop for this thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Run the async transaction processing
        loop.run_until_complete(process_transaction_webhook(signature))
        
    except Exception as e:
        logger.error(f"❌ Error in async transaction processing: {e}")
    finally:
        try:
            loop.close()
        except:
            pass

async def process_transaction_webhook(signature):
    """Process a single transaction from webhook"""
    try:
        logger.info(f"🔄 Processing webhook transaction: {signature[:8]}...")
        
        # Get transaction details
        transaction_details = bot_instance.get_transaction_details(signature)
        
        if not transaction_details:
            logger.warning(f"❌ Could not fetch details for webhook transaction {signature[:8]}...")
            return False
        
        # Analyze the transaction
        analyzed_tx = bot_instance.analyze_transaction(transaction_details)
        
        if not analyzed_tx:
            logger.info(f"🔍 Webhook transaction {signature[:8]}... not relevant to our receiver")
            bot_instance._seen_transactions.add(signature)
            return False
        
        sol_amount = analyzed_tx.get("sol_amount", 0.0)
        sender = analyzed_tx.get("sender")
        
        if sol_amount < bot_instance.min_payment_sol:
            logger.info(f"🗑️ Webhook dust transaction filtered: {signature[:8]}... ({sol_amount:.6f} SOL)")
            bot_instance._seen_transactions.add(signature)
            
            # Save filtered transaction to detailed records
            bot_instance.add_transaction_record(
                received_signature=signature,
                sol_amount=sol_amount,
                wallet_address=sender if sender else "unknown",
                status="filtered"
            )
            bot_instance._save_persistent_data()
            
            return False
        
        logger.info(f"💰 Webhook payment detected: {sol_amount:.6f} SOL from {sender[:8] if sender else 'unknown'}...")
        
        # Check token balance
        admin_balance = bot_instance.get_admin_token_balance()
        is_first_time = sender and sender not in bot_instance._airdrop_users
        required_tokens = bot_instance.calculate_required_tokens(sol_amount, is_first_time)
        
        if required_tokens > admin_balance:
            logger.warning(f"❌ Insufficient tokens for webhook transaction {signature[:8]}... - Need {required_tokens:,}, have {admin_balance:,}")
            return False
        
        # Process the payment
        payment_processed = await bot_instance.process_real_payment(signature)
        
        if payment_processed and payment_processed != "DUST_FILTERED":
            bot_instance._seen_transactions.add(signature)
            bot_instance._save_persistent_data()
            logger.info(f"✅ Webhook transaction {signature[:8]}... processed successfully!")
            return True
        else:
            logger.warning(f"❌ Failed to process webhook transaction {signature[:8]}...")
            return False
            
    except Exception as e:
        logger.error(f"❌ Error processing webhook transaction {signature[:8]}...: {e}")
        return False

@app.route('/webhook/test', methods=['POST'])
def test_webhook():
    """Test endpoint for webhook functionality"""
    try:
        test_data = request.get_json() or {"test": "webhook"}
        logger.info(f"🧪 Test webhook received: {test_data}")
        
        return jsonify({
            "status": "test_success",
            "received_data": test_data,
            "timestamp": datetime.now().isoformat(),
            "bot_ready": bot_instance is not None
        })
        
    except Exception as e:
        logger.error(f"❌ Test webhook error: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    logger.info("🚀 Starting CR7 Token Webhook Server...")
    
    # Initialize bot
    if not setup_bot():
        logger.error("❌ Failed to initialize bot - exiting")
        exit(1)
    
    logger.info("✅ Webhook server ready for QuickNode notifications")
    
    # Start Flask app
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=False,  # Set to False for production
        threaded=True
    )