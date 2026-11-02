"""
New Bot Welcomer System
Handles welcome/goodbye messages when members join/leave.
Configuration read from Firebase web panel.
"""

import discord
from discord import app_commands
from discord.ext import commands
from firebase_admin import firestore
import logging

logger = logging.getLogger(__name__)

# Get Firebase db
db = firestore.client() if firestore else None

class WelcomerSystem(commands.Cog):
    """Welcomer/goodbye system cog."""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = self._load_config()
    
    def _load_config(self):
        """Load welcomer configuration from Firebase."""
        try:
            config_doc = db.collection('new_bot_config').document('settings').get()
            if config_doc.exists:
                config = config_doc.to_dict()
                return config.get('welcomer_config', {
                    'enabled': True,
                    'channel_id': None,
                    'welcome_message': 'Welcome to the server, {member.mention}! 🎉',
                    'goodbye_message': 'Goodbye, {member.mention}. We will miss you! 👋',
                    'role_assignment': [],
                })
        except Exception as e:
            logger.error(f"Error loading welcomer config: {e}")
        
        return {
            'enabled': True,
            'channel_id': None,
            'welcome_message': 'Welcome to the server, {member.mention}! 🎉',
            'goodbye_message': 'Goodbye, {member.mention}. We will miss you! 👋',
            'role_assignment': [],
        }
    
    @app_commands.command(name="setwelcomemessage", description="Set the welcome message")
    @app_commands.describe(message="Welcome message (use {member.mention} for mention)")
    async def set_welcome_message(self, interaction: discord.Interaction, message: str):
        """Set the welcome message."""
        try:
            db.collection('new_bot_config').document('settings').update({
                'welcomer_config.welcome_message': message
            })
            
            await interaction.response.send_message(
                "✅ Welcome message updated!",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error setting welcome message: {e}")
            await interaction.response.send_message(
                "❌ An error occurred.",
                ephemeral=True
            )
    
    @app_commands.command(name="setgoodbyemessage", description="Set the goodbye message")
    @app_commands.describe(message="Goodbye message (use {member.mention} for mention)")
    async def set_goodbye_message(self, interaction: discord.Interaction, message: str):
        """Set the goodbye message."""
        try:
            db.collection('new_bot_config').document('settings').update({
                'welcomer_config.goodbye_message': message
            })
            
            await interaction.response.send_message(
                "✅ Goodbye message updated!",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error setting goodbye message: {e}")
            await interaction.response.send_message(
                "❌ An error occurred.",
                ephemeral=True
            )
    
    @app_commands.command(name="setwelcomerchannel", description="Set the welcome channel")
    @app_commands.describe(channel="Channel ID for welcome messages")
    async def set_welcomer_channel(self, interaction: discord.Interaction, channel: str):
        """Set the welcome channel."""
        try:
            # Extract channel ID from mention or raw ID
            channel_id = channel.replace('<#', '').replace('>', '').strip()
            
            db.collection('new_bot_config').document('settings').update({
                'welcomer_config.channel_id': channel_id
            })
            
            # Send test message
            channel_obj = interaction.guild.get_channel(int(channel_id)) if channel_id.isdigit() else None
            if channel_obj:
                await channel_obj.send(
                    f"👋 **Welcome System Test**\n"
                    f"Welcome messages are now configured for this channel.\n"
                    f"Use `/setwelcomemessage` to customize the message."
                )
            
            await interaction.response.send_message(
                f"✅ Welcome channel set to {channel_obj.mention if channel_obj else channel_id}",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error setting welcome channel: {e}")
            await interaction.response.send_message(
                "❌ An error occurred. Please provide a valid channel ID.",
                ephemeral=True
            )
    
    @app_commands.command(name="setroleonjoin", description="Set role to assign on join")
    @app_commands.describe(role="Role ID to assign when members join")
    async def set_role_on_join(self, interaction: discord.Interaction, role: str):
        """Set role to assign on join."""
        try:
            role_id = role.replace('<#', '').replace('>', '').strip()
            
            db.collection('new_bot_config').document('settings').update({
                'welcomer_config.role_assignment': [role_id]
            })
            
            await interaction.response.send_message(
                f"✅ Role {role} will be assigned to new members!",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error setting role on join: {e}")
            await interaction.response.send_message(
                "❌ An error occurred.",
                ephemeral=True
            )

async def setup(bot: commands.Bot):
    """Setup function for adding the cog to the bot."""
    cog = WelcomerSystem(bot)
    await bot.add_cog(cog)
    logger.info("👋 WelcomerSystem cog loaded successfully")