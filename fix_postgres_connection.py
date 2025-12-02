#!/usr/bin/env python3
"""
Fix PostgreSQL connection and create backup system for Railway deployment
"""

import os
import json
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_database_url():
    """Check if DATABASE_URL is properly configured"""
    print("🔍 Checking DATABASE_URL configuration...")
    
    db_url = os.getenv('DATABASE_URL')
    if not db_url:
        print("❌ DATABASE_URL environment variable not set!")
        print("💡 You need to set DATABASE_URL in Railway environment variables")
        return False
    
    print(f"✅ DATABASE_URL found: {db_url[:20]}...")
    
    # Check if it's a valid PostgreSQL URL
    if not db_url.startswith('postgresql://'):
        print("❌ DATABASE_URL is not a valid PostgreSQL URL!")
        print("💡 It should start with 'postgresql://'")
        return False
    
    print("✅ DATABASE_URL format is correct")
    return True

def test_postgres_connection():
    """Test PostgreSQL connection"""
    print("\n🔍 Testing PostgreSQL connection...")
    
    try:
        import psycopg2
        print("✅ psycopg2 library available")
    except ImportError:
        print("❌ psycopg2 not installed!")
        return False
    
    db_url = os.getenv('DATABASE_URL')
    if not db_url:
        print("❌ No DATABASE_URL to test")
        return False
    
    try:
        print("🔄 Attempting to connect to PostgreSQL...")
        connection = psycopg2.connect(db_url)
        cursor = connection.cursor()
        
        # Test basic query
        cursor.execute("SELECT version();")
        version = cursor.fetchone()[0]
        print(f"✅ PostgreSQL connected successfully!")
        print(f"📊 Version: {version}")
        
        # Test table access
        cursor.execute("SELECT COUNT(*) FROM cr7_bot_data;")
        count = cursor.fetchone()[0]
        print(f"📊 Records in cr7_bot_data table: {count}")
        
        cursor.close()
        connection.close()
        return True
        
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        return False

def create_backup_system():
    """Create a backup system that saves data to GitHub"""
    print("\n📦 Creating backup system...")
    
    backup_script = '''#!/usr/bin/env python3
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
'''
    
    with open('github_backup.py', 'w') as f:
        f.write(backup_script)
    
    print("✅ Created github_backup.py")
    
    # Make it executable
    os.chmod('github_backup.py', 0o755)
    print("✅ Made backup script executable")

def create_railway_fix():
    """Create instructions to fix Railway PostgreSQL connection"""
    print("\n🚂 Railway PostgreSQL Fix Instructions:")
    print("=" * 50)
    
    instructions = """
# Railway PostgreSQL Connection Fix

## Step 1: Check Railway Database Service
1. Go to your Railway project dashboard
2. Make sure you have a PostgreSQL database service added
3. If not, add one: "New Service" → "Database" → "PostgreSQL"

## Step 2: Get the DATABASE_URL
1. Click on your PostgreSQL service
2. Go to "Variables" tab
3. Copy the `DATABASE_URL` value
4. It should look like: postgresql://user:password@host:port/database

## Step 3: Set Environment Variable
1. Go to your web service (the bot)
2. Go to "Variables" tab
3. Add new variable:
   - Name: DATABASE_URL
   - Value: [paste the DATABASE_URL from step 2]

## Step 4: Redeploy
1. Go to "Deployments" tab
2. Click "Redeploy" to restart with new environment variable

## Step 5: Verify Connection
After redeploy, check the logs for:
✅ PostgreSQL connected and initialized
✅ Storage status: healthy (PostgreSQL: True)

## Alternative: Use GitHub Backup System
If PostgreSQL continues to fail, use the backup system:
1. Run: python3 github_backup.py (to backup)
2. Run: python3 github_backup.py restore (to restore)
"""
    
    with open('RAILWAY_POSTGRES_FIX.md', 'w') as f:
        f.write(instructions)
    
    print("✅ Created RAILWAY_POSTGRES_FIX.md with instructions")

def main():
    """Main function"""
    print("🔧 PostgreSQL Connection Fix & Backup System")
    print("=" * 50)
    
    # Check DATABASE_URL
    db_url_ok = check_database_url()
    
    # Test PostgreSQL connection
    if db_url_ok:
        postgres_ok = test_postgres_connection()
    else:
        postgres_ok = False
    
    # Create backup system
    create_backup_system()
    
    # Create Railway fix instructions
    create_railway_fix()
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 SUMMARY:")
    print(f"DATABASE_URL configured: {'✅ YES' if db_url_ok else '❌ NO'}")
    print(f"PostgreSQL connection: {'✅ WORKING' if postgres_ok else '❌ FAILED'}")
    
    if postgres_ok:
        print("\n🎉 PostgreSQL is working! Your bot should save to database.")
    else:
        print("\n⚠️ PostgreSQL not working. Solutions:")
        print("1. Follow instructions in RAILWAY_POSTGRES_FIX.md")
        print("2. Use GitHub backup system: python3 github_backup.py")
        print("3. Check Railway environment variables")

if __name__ == "__main__":
    main()
