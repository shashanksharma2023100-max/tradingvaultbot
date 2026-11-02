"""
New Bot Embed Utilities
Helper functions for creating professional embeds.
"""

import discord
from datetime import datetime, timezone


def create_embed(title: str, description: str, color: discord.Color = None,
                 message_type: str = "general", **kwargs) -> discord.Embed:
    """Create a professional embed with consistent styling.
    
    Args:
        title: Embed title
        description: Embed description
        color: Embed color
        message_type: Type of message for styling
        **kwargs: Additional parameters (fields, thumbnail, etc.)
    
    Returns:
        discord.Embed: Configured embed
    """
    if color is None:
        # Default colors based on message type
        default_colors = {
            "general": discord.Color.from_rgb(54, 57, 62),  # Professional dark gray
            "ticket": discord.Color.from_rgb(54, 57, 62),
            "payment": discord.Color.green(),
            "giveaway": discord.Color.gold(),
            "error": discord.Color.red(),
            "success": discord.Color.green(),
            "warning": discord.Color.gold(),
        }
        color = default_colors.get(message_type, discord.Color.from_rgb(54, 57, 62))
    
    embed = discord.Embed(
        title=title,
        description=description,
        color=color,
        timestamp=datetime.now(timezone.utc)
    )
    
    # Set default footer
    embed.set_footer(text="Made by Shashank Sharma", icon_url=None)
    
    # Add fields if provided
    if "fields" in kwargs:
        for name, value, inline in kwargs["fields"]:
            embed.add_field(name=name, value=value, inline=inline)
    
    # Add thumbnail if provided
    if "thumbnail" in kwargs and kwargs["thumbnail"]:
        embed.set_thumbnail(url=kwargs["thumbnail"])
    
    return embed


def create_ticket_embed(title: str, description: str, category: str = "General Support",
                        priority: str = "Medium", **kwargs) -> discord.Embed:
    """Create a ticket system embed."""
    colors = {
        "Low": discord.Color.green(),
        "Medium": discord.Color.blue(),
        "High": discord.Color.red(),
    }
    
    embed = discord.Embed(
        title=f"🎫 {title}",
        description=description,
        color=colors.get(priority, discord.Color.blue()),
        timestamp=datetime.now(timezone.utc)
    )
    
    # Add category and priority
    embed.add_field(name="Category", value=category, inline=True)
    embed.add_field(name="Priority", value=f"🔹 {priority}", inline=True)
    embed.add_field(name="Ticket ID", value=f"`{kwargs.get('ticket_id', 'pending')}`", inline=False)
    
    embed.set_footer(text="Made by Shashank Sharma")
    
    return embed


def create_payment_embed(title: str, description: str, amount: float = None,
                         wallet: str = None, **kwargs) -> discord.Embed:
    """Create a payment system embed."""
    embed = discord.Embed(
        title=title,
        description=description,
        color=discord.Color.green(),
        timestamp=datetime.now(timezone.utc)
    )
    
    if amount:
        embed.add_field(name="Amount", value=f"₹{amount}" if amount else "Flexible", inline=True)
    
    if wallet:
        embed.add_field(name="Wallet", value=wallet, inline=True)
    
    embed.set_footer(text="Made by Shashank Sharma")
    
    # Add QR code instruction
    if kwargs.get('show_qr', True):
        embed.add_field(
            name="📱 Instructions",
            value="Scan the QR code below or use the wallet address above",
            inline=False
        )
    
    return embed


def create_giveaway_embed(title: str, description: str, prize: str, 
                          end_time: datetime, winners: int = 1,
                          **kwargs) -> discord.Embed:
    """Create a giveaway system embed."""
    embed = discord.Embed(
        title=f"🎉 {title}",
        description=description,
        color=discord.Color.gold(),
        timestamp=end_time
    )
    
    embed.add_field(name="Prize", value=prize, inline=False)
    embed.add_field(name="Winners", value=f"{winners} ", inline=True)
    embed.add_field(name="Ends", value=f"<t:{int(end_time.timestamp())}:R>", inline=True)
    embed.set_footer(text="React with 🎉 to enter!")
    
    return embed