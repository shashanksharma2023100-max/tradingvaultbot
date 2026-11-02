"""
New Bot Invite Tracker
Tracks invites, leaderboards, and invite history.
Configuration read from Firebase web panel.
"""

import discord
from discord import app_commands
from discord.ext import commands
from firebase_admin import firestore
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Get Firebase db
db = firestore.client() if firestore else None

class InviteTracker(commands.Cog):
    """Invite tracker cog."""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = self._load_config()
    
    def _load_config(self):
        """Load invite tracker configuration from Firebase."""
        try:
            config_doc = db.collection('new_bot_config').document('settings').get()
            if config_doc.exists:
                config = config_doc.to_dict()
                return config.get('invite_config', {
                    'leaderboard_channel': None,
                    'top_invitees_role': None,
                    'top_invitees_limit': 10,
                })
        except Exception as e:
            logger.error(f"Error loading invite config: {e}")
        
        return {
            'leaderboard_channel': None,
            'top_invitees_role': None,
            'top_invitees_limit': 10,
        }
    
    @app_commands.command(name="invites", description="Check your invite count")
    async def check_invites(self, interaction: discord.Interaction, member: discord.Member = None):
        """Check invite count for a member."""
        try:
            target = member or interaction.user
            guild = interaction.guild
            
            # Calculate invites
            invites = await guild.invites()
            target_invites = [inv for inv in invites if inv.inviter and inv.inviter.id == target.id]
            total_uses = sum(inv.uses for inv in target_invites)
            
            # Get creation date
            created_at = target.created_at.strftime('%B %d, %Y')
            
            embed = discord.Embed(
                title="📊 Invite Statistics",
                description=f"**User:** {target.mention}\n"
                           f"**Total Invites:** {total_uses}\n"
                           f"**Account Created:** {created_at}",
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=target.avatar.url if target.avatar else None)
            embed.set_footer(text=f"Requested by {interaction.user.name}")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error checking invites: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while checking invites.",
                ephemeral=True
            )
    
    @app_commands.command(name="leaderboard", description="View invite leaderboard")
    async def invite_leaderboard(self, interaction: discord.Interaction):
        """View the invite leaderboard."""
        try:
            config = self._load_config()
            leaderboard_channel_id = config.get('leaderboard_channel')
            top_role_id = config.get('top_invitees_role')
            limit = config.get('top_invitees_limit', 10)
            
            guild = interaction.guild
            invites = await guild.invites()
            
            # Calculate invite counts
            invite_counts = []
            for inv in invites:
                if inv.inviter:
                    invite_counts.append({
                        'user': inv.inviter,
                        'uses': inv.uses
                    })
            
            # Sort by uses (descending)
            invite_counts.sort(key=lambda x: x['uses'], reverse=True)
            invite_counts = invite_counts[:limit]
            
            # Get channel if configured
            channel = None
            if leaderboard_channel_id:
                channel = guild.get_channel(int(leaderboard_channel_id)) if leaderboard_channel_id.isdigit() else None
            
            embed = discord.Embed(
                title="📈 Invite Leaderboard",
                color=discord.Color.gold()
            )
            
            if invite_counts:
                for i, entry in enumerate(invite_counts, 1):
                    medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
                    embed.add_field(
                        name=f"{medal} {entry['user'].name}",
                        value=f"{entry['uses']} invites",
                        inline=True
                    )
            else:
                embed.description = "No invites found. Invite people to grow your server!"
            
            if channel:
                embed.set_footer(text=f"Leaderboard displayed in {channel.mention}")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error generating leaderboard: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while generating the leaderboard.",
                ephemeral=True
            )
    
    @app_commands.command(name="topinvites", description="View top invitees with role info")
    async def top_invites_info(self, interaction: discord.Interaction):
        """View top invitees and role information."""
        try:
            config = self._load_config()
            top_role_id = config.get('top_invitees_role')
            limit = config.get('top_invitees_limit', 10)
            
            guild = interaction.guild
            invites = await guild.invites()
            
            # Calculate invite counts
            invite_counts = []
            for inv in invites:
                if inv.inviter:
                    invite_counts.append({
                        'user': inv.inviter,
                        'uses': inv.uses
                    })
            
            # Sort by uses (descending)
            invite_counts.sort(key=lambda x: x['uses'], reverse=True)
            invite_counts = invite_counts[:limit]
            
            # Get role if configured
            role = None
            if top_role_id:
                role = guild.get_role(int(top_role_id)) if top_role_id.isdigit() else None
            
            embed = discord.Embed(
                title="🏆 Top Invitees",
                color=discord.Color.green()
            )
            
            if invite_counts:
                for i, entry in enumerate(invite_counts, 1):
                    embed.add_field(
                        name=f"{i}. {entry['user'].name}",
                        value=f"{entry['uses']} invites",
                        inline=False
                    )
                
                if role:
                    embed.set_footer(
                        text=f"Top invitees will receive role: {role.name}"
                    )
            else:
                embed.description = "No invites found yet."
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing top invites: {e}")
            await interaction.response.send_message(
                "❌ An error occurred.",
                ephemeral=True
            )

async def setup(bot: commands.Bot):
    """Setup function for adding the cog to the bot."""
    cog = InviteTracker(bot)
    await bot.add_cog(cog)
    logger.info("📊 InviteTracker cog loaded successfully")