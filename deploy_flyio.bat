@echo off
REM Fly.io deployment script for CR7 Token Bot (Windows)

echo 🚀 CR7 Token Bot - Fly.io Deployment
echo ======================================

REM Check if flyctl is installed
flyctl version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ flyctl not found. Please install Fly.io CLI first:
    echo    https://fly.io/docs/hands-on/install-flyctl/
    pause
    exit /b 1
)

REM Check if logged in
flyctl auth whoami >nul 2>&1
if %errorlevel% neq 0 (
    echo 🔐 Please log in to Fly.io first:
    flyctl auth login
)

echo.
echo 📋 Deployment Steps:
echo 1. Create Fly.io app (if needed)
echo 2. Create persistent volume for data storage
echo 3. Deploy the bot
echo.

REM Create app if it doesn't exist
echo 📦 Creating Fly.io app...
flyctl apps create cr7-token-bot --generate-name 2>nul || echo App may already exist

REM Create volume for persistent storage
echo 💾 Creating persistent volume...
flyctl volumes create cr7_data --region iad --size 1 2>nul || echo Volume may already exist

REM Set secrets instruction
echo.
echo 🔐 IMPORTANT: Set your secrets before deployment:
echo.
echo flyctl secrets set TELEGRAM_BOT_TOKEN="your_bot_token_here"
echo flyctl secrets set TELEGRAM_GROUP_ID="your_group_id_here"
echo flyctl secrets set TOKEN_MINT="your_token_mint_here"
echo flyctl secrets set WALLET_PRIVATE_KEY="your_private_key_here"
echo.
echo Press Enter when you've set the secrets...
pause >nul

REM Deploy the app
echo 🚀 Deploying CR7 Token Bot...
flyctl deploy

echo.
echo ✅ Deployment complete!
echo.
echo 📊 Useful commands:
echo flyctl status        - Check app status
echo flyctl logs          - View app logs
echo flyctl ssh console   - SSH into the container
echo flyctl scale count 1 - Ensure only 1 instance runs
echo flyctl volumes list  - Check persistent storage
echo.
echo 🔍 Monitor your bot:
echo flyctl logs --follow
pause