"""
New Bot Giveaway System
Handles giveaway creation, management, and rerolling.
Configuration read from Firebase web panel.
"""

import discord
from discord import app_commands
from discord.ext import commands
from firebase_admin import firestore
import logging
import random

logger = logging.getLogger(__name__)

# Get Firebase db
db = firestore.client() if firestore else None

class GiveawaySystem(commands.Cog):
    """Giveaway system cog."""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = self._load_config()
    
    def _load_config(self):
        """Load giveaway configuration from Firebase."""
        try:
            config_doc = db.collection('new_bot_config').document('settings').get()
            if config_doc.exists:
                config = config_doc.to_dict()
                return config.get('giveaway_config', {
                    'default_duration_hours': 24,
                    'required_roles': [],
                    'announcement_channel': None,
                })
        except Exception as e:
            logger.error(f"Error loading giveaway config: {e}")
        
        return {
            'default_duration_hours': 24,
            'required_roles': [],
            'announcement_channel': None,
        }
    
    @app_commands.command(name="giveaway", description="Create a giveaway")
    @app_commands.describe(
        duration="Duration in hours (1-168)",
        prize="Prize description",
        winners="Number of winners (1-10)",
        mention="Mention role or @everyone"
    )
    async def create_giveaway(self, interaction: discord.Interaction, 
                             duration: int,
                             prize: str,
                             winners: int = 1,
                             mention: str = "@everyone"):
        """Create a new giveaway."""
        try:
            config = self._load_config()
            default_duration = config.get('default_duration_hours', 24)
            
            if duration < 1 or duration > 168:
                await interaction.response.send_message(
                    "❌ Duration must be between 1 and 168 hours.",
                    ephemeral=True
                )
                return
            
            if winners < 1 or winners > 10:
                await interaction.response.send_message(
                    "❌ Winners must be between 1 and 10.",
                    ephemeral=True
                )
                return
            
            # Calculate end time
            end_time = discord.utils.utcnow() + discord.timedelta(hours=duration)
            
            # Create giveaway embed
            embed = discord.Embed(
                title="🎉 Giveaway!",
                description=f"**Prize:** {prize}\n"
                           f"**Hosted by:** {interaction.user.mention}\n"
                           f"**Winners:** {winners}\n"
                           f"**Ends:** <t:{int(end_time.timestamp())}:R>",
                color=discord.Color.gold()
            )
            embed.set_footer(text=f"Duration: {duration} hours")
            
            # Send giveaway
            target = interaction.mention if mention.lower() == "@everyone" else mention
            message = await interaction.channel.send(
                f"{target} {embed}",
                view=GiveawayView(self.bot, duration, winners)
            )
            
            # Add reaction
            await message.add_reaction("🎉")
            
            # Store giveaway info
            giveaway_data = {
                'message_id': message.id,
                'channel_id': interaction.channel.id,
                'guild_id': interaction.guild.id,
                'prize': prize,
                'hosted_by': interaction.user.id,
                'duration_hours': duration,
                'winners': winners,
                'end_time': end_time.isoformat(),
                'started_at': discord.utils.utcnow().isoformat(),
                'ended': False
            }
            
            db.collection('new_bot_config').document('giveaways').collection(
                f'giveaway_{message.id}').set(giveaway_data)
            
            await interaction.response.send_message(
                f"🎉 Giveaway started! Ends in {duration} hours.",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error creating giveaway: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while creating the giveaway.",
                ephemeral=True
            )
    
    @app_commands.command(name="endgiveaway", description="End a giveaway early")
    @app_commands.describe(message_id="Message ID of the giveaway")
    async def end_giveaway(self, interaction: discord.Interaction, message_id: int):
        """End a giveaway early."""
        try:
            # Get giveaway data
            giveaway_doc = db.collection('new_bot_config').document('giveaways').collection(
                f'giveaway_{message_id}').get()
            
            if not giveaway_doc.exists:
                await interaction.response.send_message(
                    "❌ Giveaway not found.",
                    ephemeral=True
                )
                return
            
            data = giveaway_doc.to_dict()
            
            # Delete the giveaway document
            db.collection('new_bot_config').document('giveaways').collection(
                f'giveaway_{message_id}').delete()
            
            # Find and edit the message
            channel = self.bot.get_channel(data['channel_id'])
            if channel:
                message = await channel.fetch_message(message_id)
                # Edit message to mark as ended
                embed = message.embeds[0] if message.embeds else discord.Embed()
                embed.description += "\n\n🔒 **Ended early by staff**"
                await message.edit(embed=embed)
            
            await interaction.response.send_message(
                "✅ Giveaway ended early.",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error ending giveaway: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while ending the giveaway.",
                ephemeral=True
            )
    
    @app_commands.command(name="reroll", description="Reroll a giveaway")
    @app_commands.describe(message_id="Message ID of the giveaway")
    async def reroll_giveaway(self, interaction: discord.Interaction, message_id: int):
        """Reroll a giveaway to pick new winners."""
        try:
            giveaway_doc = db.collection('new_bot_config').document('giveaways').collection(
                f'giveaway_{message_id}').get()
            
            if not giveaway_doc.exists:
                await interaction.response.send_message(
                    "❌ Giveaway not found.",
                    ephemeral=True
                )
                return
            
            data = giveaway_doc.to_dict()
            end_time = discord.utils.utcnow() + discord.timedelta(
                hours=data.get('duration_hours', 24)
            )
            
            # Fetch the message
            channel = self.bot.get_channel(data['channel_id'])
            if not channel:
                await interaction.response.send_message(
                    "❌ Could not find giveaway channel.",
                    ephemeral=True
                )
                return
            
            message = await channel.fetch_message(message_id)
            
            # Get users who reacted
            users = []
            try:
                async for reaction in message.reactions:
                    if str(reaction.emoji) == "🎉":
                        async for user in reaction.users():
                            if not user.bot:
                                users.append(user)
            except Exception as e:
                logger.warning(f"Could not fetch reactants: {e}")
            
            # Pick random winners
            if len(users) < data.get('winners', 1):
                winners_count = len(users)
            else:
                winners_count = data.get('winners', 1)
            
            selected = random.sample(users, min(winners_count, len(users)))
            
            winner_mentions = ", ".join([f"{winner.mention}" for winner in selected])
            
            embed = discord.Embed(
                title="🎉 Giveaway Reroll!",
                description=f"**Prize:** {data.get('prize', 'Unknown')}\n"
                           f"**Hosted by:** {data.get('hosted_by', 'Unknown')}\n"
                           f"**Winners:** {winner_mentions}\n"
                           f"**Ends:** <t:{int(discord.utils.utcnow().timestamp() + data.get('duration_hours', 24) * 3600)}:R>",
                color=discord.Color.gold()
            )
            
            await message.edit(embed=embed)
            await interaction.response.send_message(
                f"🎉 Giveaway rerolled! Winners: {winner_mentions}",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error rerolling giveaway: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while rerolling the giveaway.",
                ephemeral=True
            )

async def setup(bot: commands.Bot):
    """Setup function for adding the cog to the bot."""
    cog = GiveawaySystem(bot)
    await bot.add_cog(cog)
    logger.info("🎉 GiveawaySystem cog loaded successfully")