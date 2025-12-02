@echo off
echo ========================================
echo    CR7 Token Bot - Quick Start
echo ========================================
echo.
echo Installing dependencies...
pip install -r requirements.txt
echo.
echo Choose an option:
echo 1. Setup Configuration (First time setup)
echo 2. Real-time Monitoring Bot (Recommended)
echo 3. Advanced Solscan Bot
echo.
set /p choice="Enter choice (1, 2, or 3): "
if "%choice%"=="1" (
    echo Starting Configuration Setup...
    python setup_config.py
    echo.
    echo Configuration complete! Now you can start the bot.
    echo Run this script again and choose option 2 or 3.
    pause
) else if "%choice%"=="2" (
    echo Starting Real-time Monitoring Bot...
    python real_monitoring_bot.py
) else if "%choice%"=="3" (
    echo Starting Advanced Solscan Bot...
    python advanced_solscan_bot.py
) else (
    echo Invalid choice. Starting Configuration Setup...
    python setup_config.py
)
echo.
echo Press Ctrl+C to stop the bot
pause
