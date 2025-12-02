# CR7 Token Bot - Railway Deployment Guide

## 🚂 **Railway.app Setup**

This guide will help you deploy the CR7 Token Bot on Railway.app for 24/7 operation.

---

## 📋 **Prerequisites**

1. **GitHub Account** (for code repository)
2. **Railway Account** (sign up at railway.app)
3. **Telegram Bot Token** (already configured)
4. **Admin Wallet with CR7 tokens** (for distribution)

---

## 🔧 **Railway Deployment Steps**

### **1. Prepare Your Repository**

Ensure your project has these Railway-compatible files:
- ✅ `Procfile` - Tells Railway how to start your bot
- ✅ `requirements.txt` - Python dependencies
- ✅ `railway.json` - Railway configuration
- ✅ `railway_utils.py` - Railway storage utilities
- ✅ `real_monitoring_bot.py` - Your updated bot code

### **2. Deploy to Railway**

#### **Option A: GitHub Integration (Recommended)**
1. **Push code to GitHub** (if not already done)
2. **Go to railway.app** and sign in
3. **Click "New Project"**
4. **Select "Deploy from GitHub repo"**
5. **Choose your CR7token repository**
6. **Railway auto-deploys!** ✨

#### **Option B: Railway CLI**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login to Railway
railway login

# Initialize project
railway init

# Deploy
railway up
```

### **3. Environment Variables**

Railway will automatically read your `config.json`, but for security, you can set environment variables:

```
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_GROUP_ID=@your_group
RECEIVER_WALLET_ADDRESS=your_receiver_wallet
```

### **4. Configure Domain (Optional)**

Railway provides a free domain, or you can use your own:
- **Free domain:** `yourapp.railway.app`
- **Custom domain:** Configure in Railway dashboard

---

## 🛡️ **Railway Storage & Persistence**

### **How Data Persistence Works:**
```
Railway Container
├── /app (your bot code)
├── /app/data (persistent storage)
│   ├── seen_transactions.json
│   ├── airdrop_users.json
│   └── user_data.json
└── /tmp (temporary files)
```

### **Storage Features:**
- ✅ **Persistent Files** - Data survives restarts/deployments
- ✅ **Automatic Backups** - Railway handles data protection
- ✅ **No Volume Setup** - Files persist automatically
- ✅ **Duplicate Prevention** - Transaction tracking works perfectly

---

## 📊 **Railway vs Fly.io Comparison**

| Feature | Railway | Fly.io |
|---------|---------|--------|
| **Deployment** | 🟢 GitHub auto-deploy | 🟡 Manual CLI |
| **Setup Complexity** | 🟢 Simple | 🟡 Docker required |
| **File Storage** | 🟢 Automatic | 🟡 Volume setup needed |
| **Monitoring** | 🟢 Built-in dashboard | 🟡 CLI tools |
| **Cost** | 🟢 $5/month | 🟢 Similar pricing |
| **Performance** | 🟢 Excellent | 🟢 Excellent |

---

## 🚀 **Post-Deployment**

### **1. Verify Bot is Running**
- Check Railway dashboard for "Deployed" status
- Look for green "Active" indicator
- Monitor deployment logs

### **2. Test Bot Functionality**
```bash
# Check logs in Railway dashboard
# Or use CLI:
railway logs
```

### **3. Monitor Performance**
Railway dashboard shows:
- ✅ **CPU/Memory usage**
- ✅ **Request metrics** 
- ✅ **Error logs**
- ✅ **Deployment history**

---

## 🔍 **Troubleshooting**

### **Common Issues:**

**Bot won't start:**
```
Check Railway logs for:
- Missing dependencies
- Config.json errors
- Import failures
```

**Storage not working:**
```
Verify:
- railway_utils.py is present
- Data directory permissions
- File path configurations
```

**Telegram connection fails:**
```
Check:
- TELEGRAM_BOT_TOKEN is correct
- Bot has proper permissions
- Group ID is valid
```

### **Getting Help:**
- **Railway Discord:** railway.app/discord
- **Railway Docs:** docs.railway.app
- **GitHub Issues:** Create issue in your repo

---

## 📈 **Railway Benefits for CR7 Bot**

### **Why Railway is Perfect:**
1. **Zero Docker Knowledge** - Deploy Python directly
2. **GitHub Integration** - Push to deploy automatically  
3. **Built-in Monitoring** - Dashboard shows everything
4. **Persistent Storage** - Files survive restarts
5. **Simple Scaling** - Easy to upgrade resources
6. **Great Support** - Active community and docs

### **Perfect for Crypto Bots:**
- ✅ **24/7 Uptime** - Professional hosting
- ✅ **Fast Deployment** - Updates deploy in minutes
- ✅ **Reliable Storage** - Transaction data is safe
- ✅ **Cost Effective** - Pay only for what you use
- ✅ **Global CDN** - Fast response times

---

## 🎯 **Next Steps**

1. **Deploy to Railway** using steps above
2. **Monitor initial deployment** in Railway dashboard
3. **Test SOL payments** with small amounts
4. **Check transaction tracking** works correctly
5. **Scale up** for production use

---

## 💡 **Pro Tips**

### **Development Workflow:**
```
Local Testing → GitHub Push → Railway Auto-Deploy ✨
```

### **Environment Management:**
- **Development:** Run locally for testing
- **Production:** Railway handles everything
- **Staging:** Use Railway staging environment

### **Monitoring Strategy:**
- **Railway Dashboard:** Overall health
- **Telegram Logs:** Bot-specific events  
- **Blockchain Explorer:** Verify transactions

---

**Your CR7 bot is now Railway-ready! 🚂✨**

Railway makes deployment simple, reliable, and stress-free. Your bot will run 24/7 with automatic duplicate prevention and persistent transaction tracking.

**Deploy once, run forever!** 🎯