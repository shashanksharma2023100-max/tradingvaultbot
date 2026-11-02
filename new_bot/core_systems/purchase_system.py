"""
New Bot Purchase System
Handles purchase ticket creation and configuration.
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

class PurchaseSystem(commands.Cog):
    """Purchase system cog for the new bot."""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = self._load_config()
    
    def _load_config(self):
        """Load purchase configuration from Firebase."""
        try:
            config_doc = db.collection('new_bot_config').document('settings').get()
            if config_doc.exists:
                config = config_doc.to_dict()
                return config.get('payment_config', {
                    'inr_wallet_address': '',
                    'ltc_wallet_address': '',
                    'preset_amounts': [],
                })
        except Exception as e:
            logger.error(f"Error loading purchase config: {e}")
        
        return {
            'inr_wallet_address': '',
            'ltc_wallet_address': '',
            'preset_amounts': [],
        }
    
    @app_commands.command(name="purchase", description="Create a purchase ticket")
    @app_commands.choose(item=["Cape", "Minecraft Account", "Discord Nitro", "Discord Boost", "Discord Decoration"])
    async def create_purchase(self, interaction: discord.Interaction, item: str):
        """Create a new purchase ticket."""
        try:
            config = self._load_config()
            inr_wallet = config.get('inr_wallet_address', '')
            ltc_wallet = config.get('ltc_wallet_address', '')
            preset_amounts = config.get('preset_amounts', [])
            
            # Determine payment method based on item
            payment_method = "UPI (INR)" if item in ["Cape"] else "Crypto (LTC)"
            
            embed_color = discord.Color.#4f46e5
            embed = discord.Embed(
                title="🛒 Purchase Ticket Created",
                description=f"**Item:** {item}\n"
                           f"**Payment Method:** {payment_method}\n"
                           f"**UPI ID:** `{inr_wallet}`\n"
                           f"**LTC Address:** `{ltc_wallet}`\n\n"
                           f"Please complete the payment and a staff member will verify your purchase.",
                color=embed_color
            )
            embed.set_footer(text="Made by Shashank Sharma")
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
            # Create purchase ticket channel
            guild = interaction.guild
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(read_messages=False),
                interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            }
            
            ticket_name = f"purchase-{interaction.user.name.lower()}-{interaction.user.id}"
            ticket_channel = await guild.create_text_channel(
                ticket_name,
                overwrites=overwrites,
                topic=f"Purchase: {item} | User: {interaction.user.mention}"
            )
            
            # Send follow-up in ticket channel
            embed2 = discord.Embed(
                title="🛒 Purchase Details",
                description=f"Ticket created for: **{item}**\n"
                           f"Payment methods available:\n"
                           f"• **UPI:** Scan QR code or use UPI ID: `{inr_wallet}`\n"
                           f"• **LTC:** Use crypto wallet: `{ltc_wallet}`\n"
                           f"• Amounts: {', '.join(preset_amounts) if preset_amounts else 'Flexible amount'}",
                color=discord.Color.green()
            )
            embed2.set_footer(text="Made by Shashank Sharma")
            
            await ticket_channel.send(embed=embed2)
            
        except Exception as e:
            logger.error(f"Error creating purchase: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while creating the purchase ticket.",
                ephemeral=True
            )
    
    @app_commands.command(name="viewpricelist", description="View the store price list")
    async def view_price_list(self, interaction: discord.Interaction):
        """View the store price list."""
        try:
            config = self._load_config()
            items = config.get('store_config', {}).get('items', [])
            
            embed = discord.Embed(
                title="💰 Store Price List",
                color=discord.Color.blue()
            )
            
            if items:
                for item in items:
                    embed.add_field(
                        name=item.get('name', 'Unknown Item'),
                        value=f"₹{item.get('price', 'N/A')}\nCategory: {item.get('category', 'Unknown')}",
                        inline=False
                    )
            else:
                embed.description = "No items configured. Use the web panel to add store items."
            
            embed.set_footer(text="Made by Shashank Sharma")
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error viewing price list: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while loading the price list.",
                ephemeral=True
            )

async def setup(bot: commands.Bot):
    """Setup function for adding the cog to the bot."""
    cog = PurchaseSystem(bot)
    await bot.add_cog(cog)
    logger.info("🛒 PurchaseSystem cog loaded successfully")