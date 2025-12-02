#!/usr/bin/env python3
"""
CR7 Token Bot Launcher
Supports both polling and webhook modes
"""

import json
import logging
import sys
import subprocess
import os

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def load_config():
    """Load configuration file"""
    try:
        with open('config.json', 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"❌ Failed to load config.json: {e}")
        return None

def main():
    """Main launcher function"""
    logger.info("🚀 CR7 Token Bot Launcher Starting...")
    
    # Load configuration
    config = load_config()
    if not config:
        logger.error("❌ Configuration not loaded - exiting")
        return 1
    
    # Check mode
    webhook_mode = config.get("WEBHOOK_MODE", False)
    
    if webhook_mode:
        logger.info("🔗 Starting in WEBHOOK mode...")
        logger.info("📡 This will start a webhook server for real-time notifications")
        
        # Validate QuickNode configuration
        quicknode_rpc = config.get("QUICKNODE_RPC", "")
        if not quicknode_rpc or "your-endpoint" in quicknode_rpc:
            logger.warning("⚠️ QuickNode RPC not configured properly!")
            logger.warning("Please update QUICKNODE_RPC in config.json with your actual endpoint")
            logger.warning("Example: https://your-endpoint.solana-mainnet.quiknode.pro/YOUR_API_KEY/")
            
            choice = input("Continue anyway? (y/N): ").lower()
            if choice != 'y':
                return 1
        
        # Start webhook server
        try:
            import webhook_server
            logger.info("✅ Webhook server started successfully")
        except ImportError:
            logger.error("❌ webhook_server.py not found")
            return 1
        except Exception as e:
            logger.error(f"❌ Failed to start webhook server: {e}")
            return 1
    
    else:
        logger.info("🔄 Starting in POLLING mode...")
        logger.info("⏰ This will check for transactions every few seconds")
        
        # Start polling bot
        try:
            import real_monitoring_bot
            import asyncio
            
            async def run_polling_bot():
                bot = real_monitoring_bot.RealMonitoringBot()
                await bot.start_real_monitoring()
            
            asyncio.run(run_polling_bot())
            
        except Exception as e:
            logger.error(f"❌ Failed to start polling bot: {e}")
            return 1
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)