# Deploying to Render

This guide will help you deploy the Trading Vault Discord bot to Render.

## Prerequisites

- A Render account (free at [render.com](https://render.com))
- A GitHub repository with your bot code
- Discord bot token
- Firebase project credentials

## Deployment Steps

### 1. Push Code to GitHub

Make sure your code is pushed to a GitHub repository:
```bash
git add .
git commit -m "Prepare for Render deployment"
git push origin main
```

### 2. Create Render Account

1. Go to [render.com](https://render.com)
2. Sign up with GitHub
3. Verify your email

### 3. Create New Web Service

1. Click **New +** in the Render dashboard
2. Select **Web Service**
3. Connect your GitHub repository
4. Configure the service:

**Name**: trading-vault-bot (or your preferred name)

**Region**: Choose the region closest to your users

**Branch**: main (or your default branch)

**Runtime**: Python 3

**Build Command**:
```
pip install -r requirements.txt
```

**Start Command**:
```
python ticket_bot.py
```

**Instance Type**: Free (Free Tier) or Standard ($7/month)

### 4. Configure Environment Variables

In the **Environment** section, add the following variables:

**Required Variables:**
- `DISCORD_TOKEN` - Your Discord bot token
- `SUPPORT_ROLE_ID` - Your support role ID
- `TICKET_CATEGORY_ID` - Your ticket category ID
- `FIREBASE_PROJECT_ID` - Firebase project ID
- `FIREBASE_PRIVATE_KEY_ID` - Firebase private key ID
- `FIREBASE_PRIVATE_KEY` - Firebase private key (with newlines)
- `FIREBASE_CLIENT_EMAIL` - Firebase client email
- `FIREBASE_CLIENT_ID` - Firebase client ID

**Optional Variables:**
- `LOG_CHANNEL_ID` - Channel for ticket transcripts
- `RATING_CHANNEL_ID` - Channel for ratings
- `VOUCH_CHANNEL_ID` - Channel for vouches
- `INVITE_ANNOUNCEMENT_CHANNEL_ID` - Channel for invite announcements
- `THUMBNAIL_URL` - Thumbnail image URL
- `BANNER_URL` - Banner image URL
- `INR_QR_URL` - INR QR code URL
- `LTC_QR_URL` - LTC QR code URL
- `INR_WALLET_ADDRESS` - INR wallet address
- `LTC_WALLET_ADDRESS` - LTC wallet address
- `GIVEAWAY_BANNER_URL` - Giveaway banner URL
- `GIVEAWAY_ALWAYS_SHOW_BANNER` - true/false
- `GIVEAWAY_CLAIM_CATEGORY_ID` - Giveaway claim category ID
- `AUTO_ROLE_ID` - Auto role ID
- `ENABLE_GIVEAWAYS` - true/false
- `ENABLE_INVITE_TRACKER` - true/false
- `ENABLE_WELCOMER` - true/false

**Important:** For the `FIREBASE_PRIVATE_KEY`, make sure to preserve the newlines. When pasting into Render, it should maintain the multi-line format.

### 5. Deploy

Click **Create Web Service** to start the deployment.

Render will:
1. Clone your repository
2. Install dependencies from `requirements.txt`
3. Start the bot with `python ticket_bot.py`

### 6. Monitor Deployment

- Watch the deployment logs in the Render dashboard
- Check for any errors during build or startup
- The bot should connect to Discord once deployment is complete

## Render-Specific Configuration

The bot is configured to detect Render's environment automatically:
- Data directory: `/opt/render/project/data_files`
- Environment detection: Checks for `RENDER` or `RENDER_SERVICE_ID` environment variables

## Free Tier Limitations

Render's free tier has some limitations:
- **Sleeps after 15 minutes of inactivity**: The bot will go to sleep if no requests are made
- **Cold starts**: Takes ~30 seconds to wake up from sleep
- **512MB RAM**: Limited memory for the bot
- **512MB disk space**: Limited storage

**For a Discord bot, the free tier may not be ideal** because:
- Discord bots need to stay connected 24/7
- The bot will go to sleep and disconnect from Discord
- When it wakes up, it may miss events while sleeping

## Recommended: Paid Tier

For reliable Discord bot hosting, use the **Standard tier ($7/month)**:
- No sleep timer
- 512MB RAM to 2GB RAM
- 10GB disk space
- 24/7 uptime
- Better performance

## Alternative: Use Render's Background Workers

If you want to use the free tier, you can use **Background Workers** instead of Web Services:

1. Create a **Background Worker** (not Web Service)
2. Use the same configuration
3. Background Workers don't sleep on the free tier

However, Background Workers on free tier still have:
- Limited CPU
- May be deprioritized during high load

## Monitoring

After deployment:

1. **Logs**: View real-time logs in the Render dashboard
2. **Metrics**: Monitor CPU, memory, and disk usage
3. **Events**: View deployment events and health checks

## Troubleshooting

### Bot Not Starting

Check the logs for:
- Missing environment variables
- Firebase connection errors
- Discord token errors
- Python import errors

### Bot Disconnecting

If the bot disconnects frequently:
- Upgrade to paid tier (free tier sleeps)
- Check logs for connection errors
- Verify Discord token is valid

### Environment Variables Not Working

- Make sure variables are set in the Render dashboard
- Restart the service after adding variables
- Check variable names match exactly (case-sensitive)

### Firebase Connection Issues

- Verify Firebase credentials are correct
- Check that Firebase project is active
- Ensure private key has proper formatting with newlines

## Updating the Bot

To update the bot after deployment:

1. Push changes to GitHub
2. Render will automatically detect the push
3. Manual deployment: Click **Manual Deploy** in Render dashboard
4. Or enable **Auto-Deploy** on push

## Support

For Render-specific issues:
- [Render Documentation](https://render.com/docs)
- [Render Community](https://community.render.com)
- [Render Status](https://status.render.com)

## Comparison: Railway vs Render

| Feature | Railway | Render Free | Render Paid |
|---------|---------|-------------|-------------|
| Free Tier | Yes | Yes | No |
| Sleep Timer | No | Yes (15 min) | No |
| Uptime | 24/7 | Intermittent | 24/7 |
| RAM | 512MB | 512MB | 512MB-2GB |
| Price | $5/mo | Free | $7/mo |
| Discord Bot Support | Excellent | Poor | Excellent |

**Recommendation**: Use Railway (already configured) or Render Paid tier for reliable Discord bot hosting.
