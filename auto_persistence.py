#!/usr/bin/env python3
"""
Automatic database persistence for Railway PostgreSQL
Zero manual intervention required - fully automatic
"""

import os
import json
import logging
import psycopg2
from typing import Any, List, Set
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class AutoPersistence:
    def __init__(self):
        self.db_url = os.getenv('DATABASE_URL')
        self.connection = None
        
        if self.db_url:
            self.init_database()
        else:
            logger.warning("No DATABASE_URL found - using file fallback")
    
    def init_database(self):
        """Initialize database tables automatically"""
        try:
            self.connection = psycopg2.connect(self.db_url)
            cursor = self.connection.cursor()
            
            # Create tables if they don't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bot_data (
                    key VARCHAR(255) PRIMARY KEY,
                    value JSONB NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            self.connection.commit()
            cursor.close()
            logger.info("✅ Database initialized successfully")
            
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            self.connection = None
    
    def save_data(self, key: str, data: Any):
        """Automatically save data - database first, file fallback"""
        # Try database first
        if self.connection:
            try:
                cursor = self.connection.cursor()
                cursor.execute("""
                    INSERT INTO bot_data (key, value) 
                    VALUES (%s, %s)
                    ON CONFLICT (key) 
                    DO UPDATE SET value = %s, updated_at = CURRENT_TIMESTAMP
                """, (key, json.dumps(data), json.dumps(data)))
                
                self.connection.commit()
                cursor.close()
                logger.debug(f"✅ Saved {key} to database")
                return True
                
            except Exception as e:
                logger.error(f"Database save failed for {key}: {e}")
        
        # Fallback to file
        try:
            with open(f"{key}.json", 'w') as f:
                json.dump(data, f)
            logger.debug(f"📁 Saved {key} to file (fallback)")
            return True
        except Exception as e:
            logger.error(f"File save failed for {key}: {e}")
            return False
    
    def load_data(self, key: str, default: Any = None):
        """Automatically load data - database first, file fallback"""
        # Try database first
        if self.connection:
            try:
                cursor = self.connection.cursor()
                cursor.execute("SELECT value FROM bot_data WHERE key = %s", (key,))
                result = cursor.fetchone()
                cursor.close()
                
                if result:
                    logger.debug(f"✅ Loaded {key} from database")
                    return json.loads(result[0])
                    
            except Exception as e:
                logger.error(f"Database load failed for {key}: {e}")
        
        # Fallback to file
        try:
            with open(f"{key}.json", 'r') as f:
                data = json.load(f)
                logger.debug(f"📁 Loaded {key} from file (fallback)")
                return data
        except:
            logger.debug(f"No data found for {key}, using default")
            return default
    
    def auto_backup_to_config(self, key: str, data: Any):
        """Automatically backup critical data to config.json"""
        try:
            # Read current config
            with open('config.json', 'r') as f:
                config = json.load(f)
            
            # Update backup fields
            if key == 'contest_progress':
                config['CONTEST_CURRENT_SOL'] = data.get('total_spent', 0.0)
            elif key == 'seen_transactions':
                config['BACKUP_TRANSACTION_COUNT'] = len(data) if isinstance(data, list) else 0
            
            # Write back to config
            with open('config.json', 'w') as f:
                json.dump(config, f, indent=2)
                
            logger.debug(f"🔄 Auto-backed up {key} to config.json")
            
        except Exception as e:
            logger.error(f"Auto backup failed: {e}")

# Global instance
auto_persist = AutoPersistence()

# Easy functions to use in your bot
def auto_save(key: str, data: Any):
    """Save data automatically with all fallbacks"""
    success = auto_persist.save_data(key, data)
    if success and key in ['contest_progress', 'seen_transactions']:
        auto_persist.auto_backup_to_config(key, data)
    return success

def auto_load(key: str, default: Any = None):
    """Load data automatically with all fallbacks"""
    return auto_persist.load_data(key, default)