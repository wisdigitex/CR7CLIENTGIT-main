#!/usr/bin/env python3
"""
Backup seen transactions to GitHub for deployment persistence
"""

import os
import json
import subprocess
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def backup_to_github():
    """Backup current seen transactions to GitHub"""
    try:
        # Load current seen transactions
        if os.path.exists('seen_transactions.json'):
            with open('seen_transactions.json', 'r') as f:
                seen_transactions = json.load(f)
        else:
            seen_transactions = {}
        
        # Create backup file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"backup_seen_transactions_{timestamp}.json"
        
        with open(backup_filename, 'w') as f:
            json.dump(seen_transactions, f, indent=2)
        
        logger.info(f"✅ Created backup: {backup_filename}")
        
        # Git operations
        try:
            # Add backup file
            subprocess.run(['git', 'add', backup_filename], check=True)
            
            # Commit with timestamp
            commit_message = f"Backup seen transactions - {timestamp}"
            subprocess.run(['git', 'commit', '-m', commit_message], check=True)
            
            # Push to GitHub
            subprocess.run(['git', 'push'], check=True)
            
            logger.info("✅ Backup pushed to GitHub successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Git operation failed: {e}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Backup failed: {e}")
        return False

def restore_from_github():
    """Restore seen transactions from latest GitHub backup"""
    try:
        # Pull latest changes
        subprocess.run(['git', 'pull'], check=True)
        
        # Find latest backup file
        backup_files = [f for f in os.listdir('.') if f.startswith('backup_seen_transactions_') and f.endswith('.json')]
        if not backup_files:
            logger.warning("⚠️ No backup files found")
            return False
        
        # Get the latest backup
        latest_backup = sorted(backup_files)[-1]
        
        # Load backup data
        with open(latest_backup, 'r') as f:
            backup_data = json.load(f)
        
        # Restore to seen_transactions.json
        with open('seen_transactions.json', 'w') as f:
            json.dump(backup_data, f, indent=2)
        
        logger.info(f"✅ Restored from backup: {latest_backup}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Restore failed: {e}")
        return False

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "restore":
        restore_from_github()
    else:
        backup_to_github()
