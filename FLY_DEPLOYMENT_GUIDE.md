# CR7 Token Bot - Fly.io Deployment Guide

## 🚀 **Fly.io Compatibility**

✅ **YES** - The CR7 Token Bot works on Fly.io with the following setup:

## 📋 **Prerequisites**

1. **Fly.io CLI** installed: https://fly.io/docs/hands-on/install-flyctl/
2. **Fly.io account** created and logged in
3. **Valid configuration** in `config.json`

## 🛠️ **What's Included for Fly.io**

### **New Files Added:**
- `Dockerfile` - Container configuration
- `fly.toml` - Fly.io app configuration
- `fly_utils.py` - Persistent storage utilities
- `deploy_flyio.bat` - Windows deployment script
- `deploy_flyio.sh` - Linux/Mac deployment script

### **Bot Modifications:**
- ✅ **Persistent storage** using Fly Volumes
- ✅ **Environment detection** (local vs Fly.io)
- ✅ **Resource optimization** for cloud deployment
- ✅ **Health checks** for monitoring

## 🚀 **Quick Deployment**

### **Option 1: Automated (Windows)**
```bash
./deploy_flyio.bat
```

### **Option 2: Automated (Linux/Mac)**
```bash
chmod +x deploy_flyio.sh
./deploy_flyio.sh
```

### **Option 3: Manual Steps**

1. **Install Fly.io CLI**
```bash
# Windows (PowerShell)
iwr https://fly.io/install.ps1 -useb | iex

# Linux/Mac
curl -L https://fly.io/install.sh | sh
```

2. **Login to Fly.io**
```bash
flyctl auth login
```

3. **Create App**
```bash
flyctl apps create cr7-token-bot
```

4. **Create Persistent Volume**
```bash
flyctl volumes create cr7_data --region iad --size 1
```

5. **Set Environment Secrets**
```bash
flyctl secrets set TELEGRAM_BOT_TOKEN="7570326283:AAE1Eg_zDJTVy8og1mRq7ADlGUVjCoXtSgY"
flyctl secrets set TELEGRAM_GROUP_ID="@testgroupbd420"
flyctl secrets set TOKEN_MINT="9FwBttHVkmTGECS8oveN26RTQYS4pjbyKf4K3C1jJZ7o"
flyctl secrets set SOLANA_RPC="https://api.mainnet-beta.solana.com"
```

6. **Deploy Bot**
```bash
flyctl deploy
```

## 💾 **Persistent Storage**

### **How It Works:**
- **Local:** Files stored in current directory
- **Fly.io:** Files stored in `/app/data` volume
- **Volume:** 1GB persistent storage survives restarts

### **Storage Files:**
```
/app/data/
├── seen_transactions.json    # Processed transaction signatures
├── airdrop_users.json       # Users who received airdrops
└── *.log                    # Bot log files
```

## 📊 **Monitoring & Management**

### **Check Status**
```bash
flyctl status
```

### **View Logs**
```bash
flyctl logs
flyctl logs --follow  # Real-time
```

### **SSH into Container**
```bash
flyctl ssh console
```

### **Scale App**
```bash
flyctl scale count 1  # Ensure single instance
flyctl scale memory 512  # Adjust memory
```

### **Check Storage**
```bash
flyctl volumes list
flyctl ssh console -C "ls -la /app/data"
```

## 🔐 **Security Considerations**

### **Environment Variables:**
- ✅ Bot token stored as Fly secret
- ✅ Group ID stored as Fly secret  
- ✅ Private key stored as Fly secret
- ✅ No sensitive data in code

### **Network Security:**
- ✅ HTTPS enforced
- ✅ Internal app communication
- ✅ No public endpoints exposed

## 💰 **Cost Estimation**

### **Fly.io Pricing:**
- **Shared CPU (1x):** ~$1.94/month
- **Memory (512MB):** ~$2.23/month
- **Volume (1GB):** ~$0.15/month
- **Total:** ~$4.32/month

### **Free Tier:**
- **Shared CPU:** 2,340 hours/month free
- **Volume:** 3GB free
- **Can run bot FREE** on Fly.io!

## ⚠️ **Important Notes**

1. **Single Instance:** Bot should run only 1 instance to prevent duplicate processing
2. **Volume Required:** Without volume, transaction history is lost on restart
3. **Resource Limits:** 512MB RAM should be sufficient for this bot
4. **Region Selection:** Choose region closest to your users

## 🔧 **Troubleshooting**

### **Bot Not Starting:**
```bash
flyctl logs
# Check for missing environment variables or configuration errors
```

### **Storage Issues:**
```bash
flyctl ssh console -C "ls -la /app/data"
flyctl volumes list
# Ensure volume is mounted and accessible
```

### **Memory Issues:**
```bash
flyctl scale memory 1024  # Increase to 1GB if needed
```

### **Telegram Connection:**
```bash
flyctl ssh console -C "python -c 'import requests; print(requests.get(\"https://api.telegram.org/bot\").status_code)'"
```

## ✅ **Deployment Checklist**

- [ ] Fly.io CLI installed and logged in
- [ ] `config.json` configured with valid settings
- [ ] Telegram bot token obtained from @BotFather
- [ ] Telegram group ID identified
- [ ] Wallet private key configured for token distribution
- [ ] Solana RPC URL configured (consider paid RPC for production)
- [ ] Volume created for persistent storage
- [ ] Environment secrets set
- [ ] Bot deployed and running
- [ ] Logs showing successful monitoring
- [ ] Test transaction processed correctly

## 🎉 **Success!**

Your CR7 Token Bot is now running on Fly.io with:
- ✅ **Persistent storage** for transaction history
- ✅ **Automatic scaling** and health checks
- ✅ **Global deployment** with low latency
- ✅ **Cost-effective** hosting (~$4/month or FREE)
- ✅ **Professional monitoring** and alerting

**Monitor with:** `flyctl logs --follow`