#!/usr/bin/env python3
"""
Simple PostgreSQL storage for Railway - Fully Automatic
Zero configuration required - just works!
"""

import os
import json
import logging
from typing import Any, List, Set

logger = logging.getLogger(__name__)

# Try to import PostgreSQL
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False
    logger.warning("psycopg2 not available - using file storage fallback")

class PostgreSQLStorage:
    def __init__(self):
        self.db_url = os.getenv('DATABASE_URL')
        self.connection = None
        
        if POSTGRES_AVAILABLE and self.db_url:
            self.connect_and_initialize()
        else:
            logger.info("PostgreSQL not available - using file storage")
    
    def connect_and_initialize(self):
        """Connect to database and create tables automatically"""
        try:
            self.connection = psycopg2.connect(self.db_url)
            self.create_tables()
            logger.info("✅ PostgreSQL connected and initialized")
        except Exception as e:
            logger.error(f"PostgreSQL connection failed: {e}")
            self.connection = None
    
    def create_tables(self):
        """Create required tables automatically"""
        try:
            cursor = self.connection.cursor()
            
            # Single table for all bot data
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cr7_bot_data (
                    data_key VARCHAR(255) PRIMARY KEY,
                    data_value JSONB NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create index for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cr7_bot_data_key 
                ON cr7_bot_data(data_key)
            """)
            
            self.connection.commit()
            cursor.close()
            logger.info("✅ Database tables created/verified")
            
        except Exception as e:
            logger.error(f"Table creation failed: {e}")
            raise
    
    def save(self, key: str, data: Any) -> bool:
        """Save data to PostgreSQL (automatic fallback to files)"""
        # Try PostgreSQL first
        if self.connection:
            try:
                cursor = self.connection.cursor()
                
                # Upsert (insert or update)
                cursor.execute("""
                    INSERT INTO cr7_bot_data (data_key, data_value, updated_at) 
                    VALUES (%s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT (data_key) 
                    DO UPDATE SET 
                        data_value = EXCLUDED.data_value,
                        updated_at = CURRENT_TIMESTAMP
                """, (key, json.dumps(data)))
                
                self.connection.commit()
                cursor.close()
                logger.debug(f"✅ Saved {key} to PostgreSQL")
                return True
                
            except Exception as e:
                logger.error(f"PostgreSQL save failed for {key}: {e}")
                # Try to reconnect
                self.connect_and_initialize()
        
        # Fallback to file storage
        return self._save_to_file(key, data)
    
    def load(self, key: str, default: Any = None) -> Any:
        """Load data from PostgreSQL (automatic fallback to files)"""
        # Try PostgreSQL first
        if self.connection:
            try:
                cursor = self.connection.cursor(cursor_factory=RealDictCursor)
                cursor.execute(
                    "SELECT data_value FROM cr7_bot_data WHERE data_key = %s", 
                    (key,)
                )
                result = cursor.fetchone()
                cursor.close()
                
                if result:
                    data = json.loads(result['data_value'])
                    logger.debug(f"✅ Loaded {key} from PostgreSQL")
                    return data
                    
            except Exception as e:
                logger.error(f"PostgreSQL load failed for {key}: {e}")
                # Try to reconnect
                self.connect_and_initialize()
        
        # Fallback to file storage
        return self._load_from_file(key, default)
    
    def _save_to_file(self, key: str, data: Any) -> bool:
        """Fallback file storage"""
        try:
            filename = f"{key}.json"
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            logger.debug(f"📁 Saved {key} to file (fallback)")
            return True
        except Exception as e:
            logger.error(f"File save failed for {key}: {e}")
            return False
    
    def _load_from_file(self, key: str, default: Any = None) -> Any:
        """Fallback file loading"""
        try:
            filename = f"{key}.json"
            with open(filename, 'r') as f:
                data = json.load(f)
                logger.debug(f"📁 Loaded {key} from file (fallback)")
                return data
        except:
            logger.debug(f"No data found for {key}, using default")
            return default
    
    def health_check(self) -> dict:
        """Check storage health"""
        status = {
            'postgres_available': POSTGRES_AVAILABLE,
            'postgres_connected': self.connection is not None,
            'database_url_configured': bool(self.db_url)
        }
        
        if self.connection:
            try:
                cursor = self.connection.cursor()
                cursor.execute("SELECT COUNT(*) FROM cr7_bot_data")
                count = cursor.fetchone()[0]
                cursor.close()
                status['records_count'] = count
                status['status'] = 'healthy'
            except Exception as e:
                status['status'] = f'error: {e}'
        else:
            status['status'] = 'using_file_fallback'
        
        return status

# Global storage instance
storage = PostgreSQLStorage()

# Simple functions for your bot
def save_data(key: str, data: Any) -> bool:
    """Save data automatically (PostgreSQL + file fallback)"""
    return storage.save(key, data)

def load_data(key: str, default: Any = None) -> Any:
    """Load data automatically (PostgreSQL + file fallback)"""
    return storage.load(key, default)

def get_storage_status() -> dict:
    """Get current storage status"""
    return storage.health_check()

# Convenience functions for specific data types
def save_seen_transactions(transactions) -> bool:
    """Save seen transactions (supports both legacy set format and new detailed dict format)"""
    if isinstance(transactions, dict):
        # New detailed format
        return save_data('seen_transactions', transactions)
    else:
        # Legacy format (set/list of signatures)
        return save_data('seen_transactions', list(transactions))

def load_seen_transactions():
    """Load seen transactions (returns dict for new format, set for legacy)"""
    data = load_data('seen_transactions', [])
    if isinstance(data, dict):
        # New detailed format
        return data
    else:
        # Legacy format - return as set for backward compatibility
        return set(data)  # Keine weitere JSON-Dekodierung notwendig

def save_contest_progress(total_spent: float) -> bool:
    """Save contest progress"""
    return save_data('contest_progress', {'total_spent': total_spent})

def load_contest_progress() -> float:
    """Load contest progress"""
    data = load_data('contest_progress', {'total_spent': 0.0})
    return data.get('total_spent', 0.0)

def save_airdrop_users(users: Set[str]) -> bool:
    """Save airdrop users"""
    return save_data('airdrop_users', list(users))

def load_airdrop_users() -> Set[str]:
    """Load airdrop users"""
    data = load_data('airdrop_users', [])
    return set(data)
