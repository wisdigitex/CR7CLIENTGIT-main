# 🚀 QuickNode Webhook Setup Guide

## Step 1: Create QuickNode Account
1. Go to https://www.quicknode.com/
2. Sign up for a free account
3. Create a new Solana Mainnet endpoint

## Step 2: Get Your RPC URL
1. In your QuickNode dashboard, copy your endpoint URL
2. It will look like: `https://your-endpoint.solana-mainnet.quiknode.pro/YOUR_API_KEY/`
3. Update `config.json`:
```json
{
  "QUICKNODE_RPC": "https://your-endpoint.solana-mainnet.quiknode.pro/YOUR_API_KEY/",
  "WEBHOOK_MODE": true
}
```

## Step 3: Deploy Webhook Server
### Option A: Railway (Recommended)
1. Connect your GitHub repo to Railway
2. Set environment variable: `PORT=5000`
3. Your webhook URL will be: `https://your-app.railway.app/webhook`

### Option B: Local Testing
1. Run: `python webhook_server.py`
2. Use ngrok for public URL: `ngrok http 5000`
3. Your webhook URL will be: `https://your-id.ngrok.io/webhook`

## Step 4: Configure QuickNode Webhook
1. In QuickNode dashboard, go to Streams
2. Create new stream with:
   - **Type**: Account Activity
   - **Network**: Solana Mainnet
   - **Account**: `DrgxvHQb9DzgBG5YkP8FyeFAbJp2M54XTzuubt3QfDZP` (your receiver wallet)
   - **Webhook URL**: Your deployed webhook URL
   - **Events**: Transaction

## Step 5: Test the Setup
1. Start your webhook server: `python launch_bot.py`
2. Send a small test transaction to your receiver wallet
3. Check logs for real-time processing

## Benefits of Webhook Mode:
- ⚡ **Instant** transaction detection (no 15-second delays)
- 🛡️ **No rate limits** from polling
- 💰 **Cost effective** (much fewer API calls)
- 🎯 **Reliable** (no missed transactions)

## Troubleshooting:
- Check webhook server logs: `tail -f webhook_server.log`
- Test health endpoint: `curl https://your-app.railway.app/health`
- Verify QuickNode stream is active in dashboard