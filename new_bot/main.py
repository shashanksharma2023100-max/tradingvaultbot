import discord
from discord.ext import commands
from firebase_admin import firestore
import sys
import os
import asyncio

# Add web panel directory to path
sys.path.insert(0, os.path.dirname(__file__))

# Import web panel config loader
from web_panel.app import load_config

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.invites = True

# Load config from web panel/Firebase
config = load_config()

bot = commands.Bot(
    command_prefix=config.get('prefix', '/'),
    intents=intents,
    activity=discord.Game(name="with /help")
)

loaded_cogs = []

@bot.event
async def on_ready():
    print(f'🤖 New Bot Logged in as {bot.user.name}')
    print(f'🆔 Bot ID: {bot.user.id}')
    print(f'📡 Web Panel Config loaded successfully')
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        print(f'🔧 Synced {len(synced)} slash command(s)')
    except Exception as e:
        print(f'⚠️ Error syncing commands: {e}')
    
    # Load extensions based on config
    await load_extensions()
    
    print(f'✅ New Bot is ready!')

async def load_extensions():
    """Dynamically load cogs/systems based on web panel config"""
    toggles = config.get('feature_toggles', {})
    
    # Load ticket system if enabled
    if toggles.get('tickets', True):
        try:
            from core_systems.ticket_system import TicketSystem
            bot.add_cog(TicketSystem(bot))
            loaded_cogs.append('TicketSystem')
            print('📝 TicketSystem loaded')
        except Exception as e:
            print(f'⚠️ Failed to load TicketSystem: {e}')
    
    # Load purchase system if enabled
    if toggles.get('purchases', True):
        try:
            from core_systems.purchase_system import PurchaseSystem
            bot.add_cog(PurchaseSystem(bot))
            loaded_cogs.append('PurchaseSystem')
            print('🛒 PurchaseSystem loaded')
        except Exception as e:
            print(f'⚠️ Failed to load PurchaseSystem: {e}')
    
    # Load giveaway system if enabled
    if toggles.get('giveaways', True):
        try:
            from community_systems.giveaway_system import GiveawaySystem
            bot.add_cog(GiveawaySystem(bot))
            loaded_cogs.append('GiveawaySystem')
            print('🎉 GiveawaySystem loaded')
        except Exception as e:
            print(f'⚠️ Failed to load GiveawaySystem: {e}')
    
    # Load welcomer system if enabled
    if toggles.get('welcomer', True):
        try:
            from community_systems.welcomer_system import WelcomerSystem
            bot.add_cog(WelcomerSystem(bot))
            loaded_cogs.append('WelcomerSystem')
            print('👋 WelcomerSystem loaded')
        except Exception as e:
            print(f'⚠️ Failed to load WelcomerSystem: {e}')
    
    # Load invite tracker if enabled
    if toggles.get('invite_tracker', True):
        try:
            from community_systems.invite_tracker import InviteTracker
            bot.add_cog(InviteTracker(bot))
            loaded_cogs.append('InviteTracker')
            print('📊 InviteTracker loaded')
        except Exception as e:
            print(f'⚠️ Failed to load InviteTracker: {e}')
    
    # Load vouch system if enabled
    if toggles.get('vouch', True):
        try:
            from community_systems.vouch_system import VouchSystem
            bot.add_cog(VouchSystem(bot))
            loaded_cogs.append('VouchSystem')
            print('🏆 VouchSystem loaded')
        except Exception as e:
            print(f'⚠️ Failed to load VouchSystem: {e}')
    
    # Load payment system if enabled
    if toggles.get('payments', True):
        try:
            from payment_systems.payment_handler import PaymentHandler
            bot.add_cog(PaymentHandler(bot))
            loaded_cogs.append('PaymentHandler')
            print('💳 PaymentHandler loaded')
        except Exception as e:
            print(f'⚠️ Failed to load PaymentHandler: {e}')
    
    print(f'📦 Loaded {len(loaded_cogs)} cog(s): {", ".join(loaded_cogs)}')

@bot.event
async def on_command_error(ctx, error):
    """Global error handler"""
    if isinstance(error, commands.CommandNotFound):
        return
    print(f'❌ Command error: {error}')

if __name__ == '__main__':
    try:
        bot.run(config.get('token', ''))
    except KeyboardInterrupt:
        print('🛑 Bot shutting down...')
    except Exception as e:
        print(f'❌ Fatal error: {e}')
        sys.exit(1)