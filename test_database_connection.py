#!/usr/bin/env python3
"""
Test script to verify PostgreSQL database connection
Run this to check if your DATABASE_URL is working correctly
"""

import os
import sys
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_database_connection():
    """Test PostgreSQL database connection"""
    
    # Check if DATABASE_URL is set
    db_url = os.getenv('DATABASE_URL')
    if not db_url:
        logger.error("❌ DATABASE_URL environment variable not set!")
        logger.info("💡 Set DATABASE_URL in Railway environment variables")
        return False
    
    logger.info(f"🔍 Found DATABASE_URL: {db_url[:20]}...")
    
    # Try to import psycopg2
    try:
        import psycopg2
        logger.info("✅ psycopg2 library available")
    except ImportError:
        logger.error("❌ psycopg2 not installed!")
        logger.info("💡 Add 'psycopg2-binary' to requirements.txt")
        return False
    
    # Test connection
    try:
        logger.info("🔄 Testing database connection...")
        connection = psycopg2.connect(db_url)
        cursor = connection.cursor()
        
        # Test basic query
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        logger.info(f"✅ Database connected successfully!")
        logger.info(f"📊 PostgreSQL version: {version}")
        
        # Test table creation
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS test_connection (
                id SERIAL PRIMARY KEY,
                test_data VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.commit()
        logger.info("✅ Test table created successfully")
        
        # Clean up
        cursor.execute("DROP TABLE IF EXISTS test_connection")
        connection.commit()
        cursor.close()
        connection.close()
        
        logger.info("🎉 Database connection test PASSED!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        logger.info("💡 Check your DATABASE_URL credentials in Railway")
        return False

def test_storage_fallback():
    """Test file storage fallback"""
    logger.info("🔄 Testing file storage fallback...")
    
    try:
        from postgresql_storage import PostgreSQLStorage
        storage = PostgreSQLStorage()
        status = storage.health_check()
        
        logger.info(f"📊 Storage status: {status}")
        
        if status['postgres_connected']:
            logger.info("✅ PostgreSQL storage working")
        else:
            logger.info("⚠️ Using file storage fallback")
            
        return True
        
    except Exception as e:
        logger.error(f"❌ Storage test failed: {e}")
        return False

if __name__ == "__main__":
    logger.info("🚀 Starting database connection test...")
    
    # Test database connection
    db_ok = test_database_connection()
    
    # Test storage system
    storage_ok = test_storage_fallback()
    
    # Summary
    logger.info("\n" + "="*50)
    logger.info("📋 TEST SUMMARY:")
    logger.info(f"Database Connection: {'✅ PASS' if db_ok else '❌ FAIL'}")
    logger.info(f"Storage System: {'✅ PASS' if storage_ok else '❌ FAIL'}")
    
    if db_ok and storage_ok:
        logger.info("🎉 All tests passed! Your database is ready.")
    else:
        logger.info("⚠️ Some tests failed. Check the issues above.")
        sys.exit(1)

