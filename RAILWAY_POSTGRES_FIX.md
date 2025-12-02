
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
