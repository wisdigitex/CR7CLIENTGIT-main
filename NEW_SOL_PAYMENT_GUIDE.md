# CR7 Token Bot - SOL Payment System Setup Guide

## 🚀 New Bot Logic Overview

The CR7 Token Bot has been updated with a revolutionary **SOL Payment System**. Instead of monitoring DEX purchases, the bot now:

1. **Monitors a receiver wallet for incoming SOL payments**
2. **Automatically calculates tokens based on SOL amount + bonus tiers**
3. **Distributes CR7 tokens directly to the sender's wallet**
4. **Provides real-time payment alerts with bonus information**

---

## 💰 Pricing Structure

- **Base Rate:** 7,000 CR7 tokens per 1 SOL
- **Bonus Tier 1:** 1+ SOL = 10% bonus
- **Bonus Tier 2:** 5+ SOL = 35% bonus

### Examples:
- 0.5 SOL = 3,500 CR7 (no bonus)
- 1.0 SOL = 7,700 CR7 (7,000 + 700 bonus = 10% bonus)
- 5.0 SOL = 47,250 CR7 (35,000 + 12,250 bonus = 35% bonus)
- 10.0 SOL = 94,500 CR7 (70,000 + 24,500 bonus = 35% bonus)

---

## ⚙️ Configuration Setup

### 1. Update config.json

Add these new fields to your `config.json`:

```json
{
  "RECEIVER_WALLET_ADDRESS": "YOUR_RECEIVER_WALLET_ADDRESS_HERE",
  "TOKEN_PRICE_PER_SOL": 7000,
  "BONUS_TIER_1_SOL": 1.0,
  "BONUS_TIER_1_PERCENTAGE": 0.10,
  "BONUS_TIER_2_SOL": 5.0,
  "BONUS_TIER_2_PERCENTAGE": 0.35
}
```

**Critical:** Set `RECEIVER_WALLET_ADDRESS` to the wallet that will receive SOL payments.

### 2. Ensure Admin Wallet Has Tokens

Your `ADMIN_WALLET_ADDRESS` must have sufficient CR7 tokens to distribute to buyers. The bot will automatically send tokens from this wallet.

### 3. Test Configuration

Run the test suite to verify everything is configured correctly:

```bash
python test_new_logic.py
```

---

## 🔄 How It Works

### Payment Detection Flow:

1. **Monitor Receiver Wallet:** Bot continuously checks the configured receiver wallet for new transactions
2. **Detect SOL Increases:** When the wallet balance increases, the bot identifies this as a payment
3. **Find Sender:** Bot traces the transaction to identify who sent the SOL
4. **Calculate Tokens:** Based on SOL amount and bonus tiers
5. **Distribute Tokens:** Automatically sends CR7 tokens to the sender's wallet
6. **Send Alert:** Posts payment notification to Telegram with bonus details

### Example Transaction:
```
User sends 2.5 SOL to receiver wallet
→ Bot detects +2.5 SOL increase
→ Identifies sender wallet
→ Calculates: 2.5 × 7,000 = 17,500 base + 1,750 bonus (10%) = 19,250 CR7
→ Sends 19,250 CR7 to sender wallet
→ Posts Telegram alert with transaction details
```

---

## 🚨 Important Changes from Old System

### OLD System (DEX Monitoring):
- Monitored Raydium/Jupiter for token purchases
- Required users to buy through DEX platforms
- Complex transaction parsing for different DEX formats

### NEW System (Direct SOL Payments):
- Users send SOL directly to receiver wallet
- Much simpler and more reliable transaction detection
- Higher profit margins (no DEX fees)
- Better user experience (just send SOL)
- Automatic bonus calculations

---

## 🛠️ Deployment Instructions

### Local Development:
```bash
# Install dependencies
pip install -r requirements.txt

# Configure Python environment
python setup_config.py

# Test the new logic
python test_new_logic.py

# Start the bot
python real_monitoring_bot.py
```

### Fly.io Cloud Deployment:
```bash
# Deploy to Fly.io
flyctl deploy

# Check status
flyctl status

# View logs
flyctl logs
```

---

## 📊 Monitoring & Alerts

### Telegram Alerts Include:
- SOL amount received
- Sender wallet address
- Base CR7 tokens calculated
- Bonus tier and percentage
- Total CR7 tokens distributed
- Transaction signature links

### Log Messages:
- Payment detection events
- Token distribution confirmations
- Error handling and recovery
- Configuration validation

---

## 🔒 Security Features

- **Duplicate Prevention:** Persistent transaction tracking prevents double-processing
- **Wallet Validation:** Confirms receiver wallet is properly configured
- **Error Recovery:** Robust error handling with automatic retries
- **Transaction Verification:** Validates SOL transfers before token distribution

---

## 🧪 Testing

Run comprehensive tests:

```bash
python test_new_logic.py
```

Tests verify:
- ✅ Configuration loading
- ✅ Token calculation with bonuses
- ✅ SOL payment detection logic
- ✅ Bonus tier scenarios

---

## 📈 Benefits of New System

1. **Simplified User Experience:** Just send SOL, get tokens
2. **Higher Profit Margins:** No DEX fees to worry about
3. **Better Reliability:** Direct wallet monitoring is more stable
4. **Automated Bonuses:** Tier-based rewards encourage larger purchases
5. **Real-time Processing:** Instant token distribution
6. **Cloud Compatible:** Works perfectly with Fly.io deployment

---

## 🔧 Troubleshooting

### Common Issues:

**Bot not detecting payments:**
- Verify `RECEIVER_WALLET_ADDRESS` is correctly set
- Check that the receiver wallet is active on Solana
- Ensure sufficient RPC connection quota

**Token distribution failing:**
- Verify admin wallet has sufficient CR7 tokens
- Check admin wallet private key is correctly configured
- Ensure admin wallet has SOL for transaction fees

**Configuration errors:**
- Run `python test_new_logic.py` to validate setup
- Check all new config fields are present
- Verify bonus percentages are decimal values (0.10 not 10)

### Support:
Check logs for detailed error messages and transaction tracking information.

---

## 🎯 Next Steps

1. **Set Receiver Wallet:** Update `RECEIVER_WALLET_ADDRESS` in config.json
2. **Fund Admin Wallet:** Ensure sufficient CR7 tokens for distribution
3. **Test Small Amount:** Send small SOL payment to verify system works
4. **Monitor Logs:** Watch for successful payment detection and distribution
5. **Deploy to Production:** Use Fly.io for reliable 24/7 operation

---

**The new SOL payment system is now ready for production use! 🚀**