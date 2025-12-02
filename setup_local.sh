#!/bin/bash
# Setup script for running CR7 Token Bot locally

echo "🤖 CR7 Token Bot - Local Setup"
echo "================================"

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed!"
    echo "💡 Please install Python 3.8 or higher"
    exit 1
fi

echo "✅ Python 3 found: $(python3 --version)"

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed!"
    echo "💡 Please install pip3"
    exit 1
fi

echo "✅ pip3 found"

# Install dependencies
echo ""
echo "📦 Installing dependencies..."
pip3 install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✅ Dependencies installed successfully!"
else
    echo "❌ Failed to install dependencies!"
    echo "💡 Try running: pip3 install -r requirements.txt"
    exit 1
fi

# Make run_local.py executable
chmod +x run_local.py

echo ""
echo "🎉 Setup complete!"
echo ""
echo "📝 Next steps:"
echo "1. Edit config.json with your bot token and settings"
echo "2. Run: python3 run_local.py"
echo ""
echo "💡 Or run directly: python3 real_monitoring_bot.py"

