"""
New Bot Payment Handler
Handles payment processing and QR code generation references.
Configuration read from Firebase web panel.
"""

import discord
from discord import app_commands
from discord.ext import commands
from firebase_admin import firestore
import logging
import os
from io import BytesIO
import qrcode

logger = logging.getLogger(__name__)

# Get Firebase db
db = firestore.client() if firestore else None


class PaymentHandler(commands.Cog):
    """Payment handler cog for the new bot."""
    
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.config = self._load_config()
    
    def _load_config(self):
        """Load payment configuration from Firebase."""
        try:
            config_doc = db.collection('new_bot_config').document('settings').get()
            if config_doc.exists:
                config = config_doc.to_dict()
                return config.get('payment_config', {
                    'inr_wallet_address': '',
                    'ltc_wallet_address': '',
                    'preset_amounts': [],
                    'qr_code_dir': 'data_files/upi_qr_codes',
                })
        except Exception as e:
            logger.error(f"Error loading payment config: {e}")
        
        return {
            'inr_wallet_address': '',
            'ltc_wallet_address': '',
            'preset_amounts': [],
            'qr_code_dir': 'data_files/upi_qr_codes',
        }
    
    @app_commands.command(name="generateqr", description="Generate a UPI QR code")
    @app_commands.describe(
        amount="Amount in INR",
        note="Transaction note (optional)"
    )
    async def generate_qr(self, interaction: discord.Interaction, 
                         amount: float,
                         note: str = "Payment"):
        """Generate a UPI QR code."""
        try:
            config = self._load_config()
            inr_wallet = config.get('inr_wallet_address', '')
            ltc_wallet = config.get('ltc_wallet_address', '')
            
            if not inr_wallet:
                await interaction.response.send_message(
                    "❌ INR wallet address not configured. Use the web panel to set it.",
                    ephemeral=True
                )
                return
            
            # Build UPI URL
            upi_url = f"upi://pay?pa={inr_wallet}"
            if amount:
                upi_url += f"&am={amount}"
            if note:
                upi_url += f"&tn={note}"
            
            # Generate QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(upi_url)
            qr.make(fit=True)
            
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Save to BytesIO
            img_buffer = BytesIO()
            img.save(img_buffer, format='PNG')
            img_buffer.seek(0)
            
            # Save to file
            os.makedirs(config.get('qr_code_dir', 'data_files/upi_qr_codes'), exist_ok=True)
            filename = f"upi_{amount}_{interaction.user.id}.png"
            filepath = os.path.join(config.get('qr_code_dir', 'data_files/upi_qr_codes'), filename)
            
            with open(filepath, 'wb') as f:
                f.write(img_buffer.getvalue())
            
            # Create embed
            embed = discord.Embed(
                title="💳 UPI QR Code",
                description=f"**Amount:** ₹{amount}\n"
                           f"**UPI ID:** `{inr_wallet}`\n"
                           f"**Note:** {note}",
                color=discord.Color.green()
            )
            
            file = discord.File(filepath, filename=filename)
            embed.set_image(url=f"attachment://{filename}")
            
            await interaction.response.send_message(embed=embed, file=file)
            
        except Exception as e:
            logger.error(f"Error generating QR code: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while generating the QR code.",
                ephemeral=True
            )
    
    @app_commands.command(name="setwallet", description="Set wallet addresses")
    @app_commands.describe(
        inr_wallet="INR UPI wallet address",
        ltc_wallet="LTC crypto wallet address"
    )
    async def set_wallet(self, interaction: discord.Interaction,
                         inr_wallet: str = None,
                         ltc_wallet: str = None):
        """Set wallet addresses."""
        try:
            updates = {}
            if inr_wallet:
                updates['inr_wallet_address'] = inr_wallet
            if ltc_wallet:
                updates['ltc_wallet_address'] = ltc_wallet
            
            db.collection('new_bot_config').document('settings').update(updates)
            
            await interaction.response.send_message(
                "✅ Wallet addresses updated!",
                ephemeral=True
            )
        except Exception as e:
            logger.error(f"Error setting wallet: {e}")
            await interaction.response.send_message(
                "❌ An error occurred.",
                ephemeral=True
            )

async def setup(bot: commands.Bot):
    """Setup function for adding the cog to the bot."""
    cog = PaymentHandler(bot)
    await bot.add_cog(cog)
    logger.info("💳 PaymentHandler cog loaded successfully")