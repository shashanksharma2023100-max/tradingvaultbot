"""
New Bot Ticket System
Handles ticket creation, management, and configuration.
Configuration read from Firebase web panel.
"""

import discord
from discord import app_commands
from discord.ext import commands
from firebase_admin import firestore
import logging

logger = logging.getLogger(__name__)

# Get Firebase db
db = firestore.client() if firestone else None

class TicketSystem(commands.Cog):
    """Ticket system cog for the new bot."""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = self._load_config()
    
    def _load_config(self):
        """Load ticket configuration from Firebase."""
        try:
            config_doc = db.collection('new_bot_config').document('settings').get()
            if config_doc.exists:
                config = config_doc.to_dict()
                return config.get('ticket_config', {
                    'categories': ['General Support', 'Claim Giveaway', 'Enquiry'],
                    'default_priority': 'Medium',
                    'ticket_color': '#4f46e5',
                    'transcript_enabled': True,
                    'auto_close_minutes': 60,
                })
        except Exception as e:
            logger.error(f"Error loading ticket config: {e}")
        
        # Return defaults
        return {
            'categories': ['General Support', 'Claim Giveaway', 'Enquiry'],
            'default_priority': 'Medium',
            'ticket_color': '#4f46e5',
            'transcript_enabled': True,
            'auto_close_minutes': 60,
        }
    
    @app_commands.command(name="ticket", description="Create a support ticket")
    @app_commands.choose(channel=["General Support", "Claim Giveaway", "Enquiry"])
    async def create_ticket(self, interaction: discord.Interaction, channel: str):
        """Create a new ticket."""
        try:
            # Get config
            config = self._load_config()
            categories = config.get('categories', ['General Support', 'Claim Giveaway', 'Enquiry'])
            
            if channel not in categories:
                await interaction.response.send_message(
                    "Invalid ticket category. Available categories: " + ", ".join(categories),
                    ephemeral=True
                )
                return
            
            # Create ticket channel
            guild = interaction.guild
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            }
            
            # Add staff roles permission
            if guild.me.guild_permissions.manage_channels:
                for role in guild.roles:
                    if role.name in ['Staff', 'Moderator', 'Admin']:
                        overwrites[role] = discord.PermissionOverwrite(
                            read_messages=True, send_messages=True, manage_channels=True
                        )
            
            # Create channel
            ticket_name = f"ticket-{interaction.user.name.lower()}-{interaction.user.id}"
            ticket_channel = await guild.create_text_channel(
                ticket_name,
                overwrites=overwrites,
                topic=f"Ticket: {channel} | User: {interaction.user.mention}"
            )
            
            # Send embed message
            embed_color = discord.Color(config.get('ticket_color', '#4f46e5'))
            embed = discord.Embed(
                title="🎫 Ticket Created",
                description=f"**Category:** {channel}\n"
                           f"**User:** {interaction.user.mention}\n"
                           f"Ticket ID: `{ticket_channel.name}`\n\n"
                           f"Please describe your issue and a staff member will assist you shortly.",
                color=embed_color
            )
            embed.set_footer(text="Made by Shashank Sharma")
            
            await ticket_channel.send(embed=embed)
            await interaction.response.send_message(
                f"✅ Ticket channel created: {ticket_channel.mention}",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error creating ticket: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while creating the ticket. Please try again later.",
                ephemeral=True
            )
    
    @app_commands.command(name="closeticket", description="Close the current ticket")
    async def close_ticket(self, interaction: discord.Interaction):
        """Close the current ticket channel."""
        try:
            ticket_channel = interaction.channel
            
            # Check if this is a ticket channel
            if not ticket_channel.name.startswith('ticket-'):
                await interaction.response.send_message(
                    "This is not a ticket channel.",
                    ephemeral=True
                )
                return
            
            # Get config
            config = self._load_config()
            transcript_enabled = config.get('transcript_enabled', True)
            
            # Create transcript if enabled
            if transcript_enabled:
                try:
                    messages = []
                    async for message in ticket_channel.history(limit=None, oldest_first=True):
                        messages.append(message)
                    
                    # Create transcript text
                    transcript_lines = [
                        f"=== Ticket: {ticket_channel.name} ===",
                        f"Created by: {ticket_channel.topic or 'Unknown'}",
                        f"Closed by: {interaction.user.name}",
                        f"Closed at: {discord.utils.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
                        "---",
                    ]
                    
                    for msg in messages:
                        author = msg.author.name
                        content = msg.content or "[Attachment or Embed]"
                        timestamp = msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
                        transcript_lines.append(f"[{timestamp}] {author}: {content}")
                    
                    transcript_lines.append("=== End of Transcript ===")
                    transcript_text = "\n".join(transcript_lines)
                    
                    # Save transcript
                    transcript_filename = f"transcript_{ticket_channel.name}.txt"
                    with open(f"data_files/{transcript_filename}", "w", encoding="utf-8") as f:
                        f.write(transcript_text)
                    
                    # Send transcript
                    embed = discord.Embed(
                        title="📄 Ticket Transcript",
                        description=f"Full transcript of {ticket_channel.name}",
                        color=discord.Color.blue()
                    )
                    embed.set_image(f"attachment://{transcript_filename}")
                    file = discord.File(f"data_files/{transcript_filename}", filename=transcript_filename)
                    await interaction.channel.send(embed=embed, file=file)
                    
                except Exception as e:
                    logger.warning(f"Failed to create transcript: {e}")
            
            # Delete the ticket channel
            await ticket_channel.delete(reason=f"Closed by {interaction.user}")
            await interaction.response.send_message(
                "🎫 Ticket closed and deleted.",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error closing ticket: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while closing the ticket.",
                ephemeral=True
            )
    
    @app_commands.command(name="reopenticket", description="Reopen a closed ticket")
    async def reopen_ticket(self, interaction: discord.Interaction):
        """Reopen a closed ticket channel."""
        try:
            ticket_channel = interaction.channel
            
            if not ticket_channel.name.startswith('ticket-'):
                await interaction.response.send_message(
                    "This is not a ticket channel.",
                    ephemeral=True
                )
                return
            
            # Overwrite permissions to allow reading/sending
            await ticket_channel.set_permissions(
                interaction.guild.default_role,
                read_messages=True,
                send_messages=True
            )
            
            await interaction.response.send_message(
                "🔓 Ticket reopened!",
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error reopening ticket: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while reopening the ticket.",
                ephemeral=True
            )

async def setup(bot: commands.Bot):
    """Setup function for adding the cog to the bot."""
    cog = TicketSystem(bot)
    await bot.add_cog(cog)
    logger.info("📝 TicketSystem cog loaded successfully")