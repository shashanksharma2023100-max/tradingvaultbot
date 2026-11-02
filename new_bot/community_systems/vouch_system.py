"""
New Bot Vouch System
Handles user vouching, ratings, and leaderboards.
Configuration read from Firebase web panel.
"""

import discord
from discord import app_commands
from discord.ext import commands
from firebase_admin import firestore
import logging
import json

logger = logging.getLogger(__name__)

# Get Firebase db
db = firestore.client() if firestore else None

class VouchSystem(commands.Cog):
    """Vouch system cog."""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = self._load_config()
    
    def _load_config(self):
        """Load vouch configuration from Firebase."""
        try:
            config_doc = db.collection('new_bot_config').document('settings').get()
            if config_doc.exists:
                config = config_doc.to_dict()
                return config.get('vouch_config', {
                    'enabled': True,
                    'rating_channel': None,
                    'leaderboard_channel': None,
                    'min_rating': 1,
                    'max_rating': 5,
                })
        except Exception as e:
            logger.error(f"Error loading vouch config: {e}")
        
        return {
            'enabled': True,
            'rating_channel': None,
            'leaderboard_channel': None,
            'min_rating': 1,
            'max_rating': 5,
        }
    
    @app_commands.command(name="vouch", description="Vouch another user")
    @app_commands.describe(
        user="User to vouch",
        rating="Rating from 1-5",
        reason="Reason for the vouch"
    )
    async def create_vouch(self, interaction: discord.Interaction, 
                          user: discord.User,
                          rating: int,
                          reason: str):
        """Create a vouch for a user."""
        try:
            config = self._load_config()
            
            if rating < config.get('min_rating', 1) or rating > config.get('max_rating', 5):
                await interaction.response.send_message(
                    f"❌ Rating must be between {config.get('min_rating', 1)} and {config.get('max_rating', 5)}.",
                    ephemeral=True
                )
                return
            
            # Check if user can vouch (has certain role or is staff)
            # For now, allow anyone
            
            # Create vouch embed
            embed = discord.Embed(
                title="🏆 New Vouch!",
                description=f"**User Vouched:** {user.mention}\n"
                           f"**By:** {interaction.user.mention}\n"
                           f"**Rating:** {rating}/5\n"
                           f"**Reason:** {reason}",
                color=discord.Color.green()
            )
            embed.set_footer(text="Trading Vault Vouch System")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Save vouch to Firebase
            vouch_data = {
                'voucher_id': interaction.user.id,
                'vouched_user_id': user.id,
                'rating': rating,
                'reason': reason,
                'timestamp': datetime.utcnow().isoformat(),
                'vouch_server': interaction.guild.id
            }
            
            db.collection('new_bot_config').document('vouches').collection(
                f'vouch_{interaction.guild.id}_{user.id}').set(vouch_data)
            
            # Send to rating channel if configured
            rating_channel_id = config.get('rating_channel')
            if rating_channel_id:
                rating_channel = guild.get_channel(int(rating_channel_id)) if guild.get_channel(int(rating_channel_id)) else None
                if rating_channel:
                    await rating_channel.send(embed=embed)
            
            # Update leaderboard if configured
            leaderboard_channel_id = config.get('leaderboard_channel')
            if leaderboard_channel_id:
                # Simple leaderboard update logic
                pass
            
        except Exception as e:
            logger.error(f"Error creating vouch: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while creating the vouch.",
                ephemeral=True
            )
    
    @app_commands.command(name="myvouches", description="View your vouch history")
    async def my_vouches(self, interaction: discord.Interaction):
        """View user's vouch history."""
        try:
            # Get all vouches for this guild
            user_id = interaction.user.id
            guild_id = interaction.guild.id
            
            vouch_docs = db.collection('new_bot_config').document('vouches').collection(
                f'vouch_{guild_id}').stream()
            
            user_vouches = []
            for doc in vouch_docs:
                data = doc.to_dict()
                if data.get('voucher_id') == user_id or data.get('vouched_user_id') == user_id:
                    user_vouches.append(data)
            
            if not user_vouches:
                await interaction.response.send_message(
                    "📝 You haven't given or received any vouches yet.",
                    ephemeral=True
                )
                return
            
            embed = discord.Embed(
                title="📜 Your Vouch History",
                color=discord.Color.blue()
            )
            
            for vouch in user_vouches[:10]:  # Show last 10
                rating = vouch.get('rating', 'N/A')
                reason = vouch.get('reason', 'No reason provided')
                timestamp = vouch.get('timestamp', 'Unknown')
                
                # Determine if user gave or received
                if vouch.get('voucher_id') == user_id:
                    target = f"vouched {<user_name>}"
                    description = f"Given: {rating}/5 - {reason}"
                else:
                    description = f"Received: {rating}/5 - {reason}"
                
                embed.add_field(
                    name=f"Vouch {'given' if vouch.get('voucher_id') == user_id else 'received'}",
                    value=f"{description}\n{timestamp[:16]}",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing my vouches: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while loading your vouch history.",
                ephemeral=True
            )
    
    @app_commands.command(name="vouchleaderboard", description="View vouch leaderboard")
    async def vouch_leaderboard(self, interaction: discord.Interaction):
        """View the vouch leaderboard."""
        try:
            guild = interaction.guild
            
            # Get all vouches for this guild
            vouch_docs = db.collection('new_bot_config').document('vouches').collection(
                f'vouch_{guild.id}').stream()
            
            # Count vouches per user
            vouch_counts = {}
            for doc in vouch_docs:
                data = doc.to_dict()
                voucher_id = data.get('voucher_id')
                if voucher_id:
                    vouch_counts[voucher_id] = vouch_counts.get(voucher_id, 0) + 1
            
            # Sort by count (descending)
            sorted_vouches = sorted(vouch_counts.items(), key=lambda x: x[1], reverse=True)
            
            embed = discord.Embed(
                title="🏆 Vouch Leaderboard",
                color=discord.Color.gold()
            )
            
            if sorted_vouches:
                for i, (user_id, count) in enumerate(sorted_vouches[:10], 1):
                    try:
                        user = guild.get_member(user_id)
                        name = user.name if user else f"User {user_id}"
                    except:
                        name = f"User {user_id}"
                    
                    medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
                    embed.add_field(
                        name=f"{medal} {name}",
                        value=f"{count} vouches",
                        inline=True
                    )
            else:
                embed.description = "No vouches found yet."
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error generating vouch leaderboard: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while generating the leaderboard.",
                ephemeral=True
            )

async def setup(bot: commands.Bot):
    """Setup function for adding the cog to the bot."""
    cog = VouchSystem(bot)
    await bot.add_cog(cog)
    logger.info("🏆 VouchSystem cog loaded successfully")