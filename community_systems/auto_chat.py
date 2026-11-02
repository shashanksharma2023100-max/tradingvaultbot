"""
Auto Chat System - Sends automatic messages to keep chat alive
"""
import discord
from discord import app_commands
import asyncio
import random
from datetime import datetime, timezone
from config import SUPPORT_ROLE_ID, ENABLE_AUTO_CHAT
from utilities.embed_utils import create_embed
from utilities.logger import bot_logger


# Default auto-chat messages
DEFAULT_AUTO_CHAT_MESSAGES = [
    "Hey everyone! How's it going? 💬",
    "What's everyone up to today? 🎮",
    "Don't forget to check out our store! 🛒",
    "Anyone want to chat? 👋",
    "Great to see everyone active! ✨",
    "Remember to invite your friends! 🚀",
    "Need help? Open a ticket! 🎫",
    "Happy gaming everyone! 🎲",
    "Who's online right now? 👀",
    "Don't miss our giveaways! 🎁",
    "Check out the latest cape deals! 🪙",
    "Stay active and earn rewards! 🏆",
    "Feel free to share your thoughts! 💭",
    "What games are you all playing? 🎯",
    "Thanks for being part of our community! ❤️",
    "Keep the chat going! 💬",
    "Anyone looking for Minecraft capes? ⛏️",
    "How's your day going? ☀️",
    "Drop a hi in the chat! 👋",
    "Community is what makes us strong! 💪"
]


# Auto-chat configuration
AUTO_CHAT_ENABLED = False
AUTO_CHAT_CHANNEL_ID = 0
AUTO_CHAT_INTERVAL = 30  # minutes
AUTO_CHAT_MESSAGES = DEFAULT_AUTO_CHAT_MESSAGES.copy()
LAST_SENT_MESSAGE = None


async def load_auto_chat_config():
    """Load auto-chat configuration from Firebase"""
    global AUTO_CHAT_ENABLED, AUTO_CHAT_CHANNEL_ID, AUTO_CHAT_INTERVAL, AUTO_CHAT_MESSAGES
    try:
        from firebase_client import get_document
        config = await get_document("config", "auto_chat")
        if config:
            AUTO_CHAT_ENABLED = config.get("enabled", False)
            AUTO_CHAT_CHANNEL_ID = config.get("channel_id", 0)
            AUTO_CHAT_INTERVAL = config.get("interval", 30)
            AUTO_CHAT_MESSAGES = config.get("messages", DEFAULT_AUTO_CHAT_MESSAGES.copy())
            bot_logger.info(f"Loaded auto-chat config: enabled={AUTO_CHAT_ENABLED}, channel={AUTO_CHAT_CHANNEL_ID}")
    except Exception as e:
        bot_logger.error(f"Error loading auto-chat config: {e}")


async def save_auto_chat_config():
    """Save auto-chat configuration to Firebase"""
    global AUTO_CHAT_ENABLED, AUTO_CHAT_CHANNEL_ID, AUTO_CHAT_INTERVAL, AUTO_CHAT_MESSAGES
    try:
        from firebase_client import set_document
        config = {
            "enabled": AUTO_CHAT_ENABLED,
            "channel_id": AUTO_CHAT_CHANNEL_ID,
            "interval": AUTO_CHAT_INTERVAL,
            "messages": AUTO_CHAT_MESSAGES
        }
        await set_document("config", "auto_chat", config)
        bot_logger.info("Saved auto-chat config to Firebase")
    except Exception as e:
        bot_logger.error(f"Error saving auto-chat config: {e}")


async def send_auto_chat_message(guild):
    """Send a random auto-chat message"""
    global LAST_SENT_MESSAGE

    if not AUTO_CHAT_ENABLED or AUTO_CHAT_CHANNEL_ID == 0:
        return

    # Check if enough time has passed since last message
    if LAST_SENT_MESSAGE:
        time_since_last = (datetime.now(timezone.utc) - LAST_SENT_MESSAGE).total_seconds()
        interval_seconds = AUTO_CHAT_INTERVAL * 60  # Convert minutes to seconds
        if time_since_last < interval_seconds:
            return  # Not time yet

    channel = guild.get_channel(AUTO_CHAT_CHANNEL_ID)
    if not channel:
        bot_logger.warning(f"Auto-chat channel {AUTO_CHAT_CHANNEL_ID} not found")
        return

    # Select a random message
    message = random.choice(AUTO_CHAT_MESSAGES)

    # Send the message
    try:
        await channel.send(message)
        LAST_SENT_MESSAGE = datetime.now(timezone.utc)
        bot_logger.info(f"Sent auto-chat message to {channel.name}: {message[:50]}...")
    except discord.Forbidden:
        bot_logger.error(f"Missing permissions to send auto-chat message in {channel.name}")
    except Exception as e:
        bot_logger.error(f"Error sending auto-chat message: {e}")


async def toggle_auto_chat_command(interaction: discord.Interaction):
    """Toggle auto-chat on/off"""
    if not ENABLE_AUTO_CHAT:
        await interaction.response.send_message("Auto-chat system is disabled.", ephemeral=True)
        return

    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can toggle auto-chat.", ephemeral=True)
        return

    global AUTO_CHAT_ENABLED
    AUTO_CHAT_ENABLED = not AUTO_CHAT_ENABLED
    await save_auto_chat_config()

    status = "enabled" if AUTO_CHAT_ENABLED else "disabled"
    embed = create_embed(
        title="✅ Auto-Chat Toggled",
        description=f"Auto-chat has been {status}.",
        color=discord.Color.green() if AUTO_CHAT_ENABLED else discord.Color.orange(),
        message_type="general",
        fields=[
            ("📊 Status", status.capitalize(), True),
            ("📺 Channel", f"<#{AUTO_CHAT_CHANNEL_ID}>" if AUTO_CHAT_CHANNEL_ID else "Not set", True),
            ("⏱️ Interval", f"{AUTO_CHAT_INTERVAL} minutes", True)
        ]
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)


async def set_auto_chat_channel_command(interaction: discord.Interaction, channel: discord.TextChannel):
    """Set the auto-chat channel"""
    if not ENABLE_AUTO_CHAT:
        await interaction.response.send_message("Auto-chat system is disabled.", ephemeral=True)
        return

    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can set the auto-chat channel.", ephemeral=True)
        return

    global AUTO_CHAT_CHANNEL_ID
    AUTO_CHAT_CHANNEL_ID = channel.id
    await save_auto_chat_config()

    embed = create_embed(
        title="✅ Auto-Chat Channel Set",
        description=f"Auto-chat messages will be sent to {channel.mention}.",
        color=discord.Color.green(),
        message_type="general"
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)


async def set_auto_chat_interval_command(interaction: discord.Interaction, minutes: int):
    """Set the auto-chat interval in minutes"""
    if not ENABLE_AUTO_CHAT:
        await interaction.response.send_message("Auto-chat system is disabled.", ephemeral=True)
        return

    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can set the auto-chat interval.", ephemeral=True)
        return

    # Validate interval (minimum 5 minutes, maximum 1440 minutes / 24 hours)
    if minutes < 5:
        await interaction.response.send_message("Interval must be at least 5 minutes.", ephemeral=True)
        return
    if minutes > 1440:
        await interaction.response.send_message("Interval cannot exceed 1440 minutes (24 hours).", ephemeral=True)
        return

    global AUTO_CHAT_INTERVAL
    AUTO_CHAT_INTERVAL = minutes
    await save_auto_chat_config()

    embed = create_embed(
        title="✅ Auto-Chat Interval Set",
        description=f"Auto-chat messages will be sent every {minutes} minutes.",
        color=discord.Color.green(),
        message_type="general",
        fields=[
            ("⏱️ Interval", f"{minutes} minutes", True),
            ("📊 Frequency", f"~{1440 // minutes} messages per day" if minutes > 0 else "Unlimited", True)
        ]
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)


async def add_auto_chat_message_command(interaction: discord.Interaction, message: str):
    """Add a message to the auto-chat list"""
    if not ENABLE_AUTO_CHAT:
        await interaction.response.send_message("Auto-chat system is disabled.", ephemeral=True)
        return

    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can add auto-chat messages.", ephemeral=True)
        return

    global AUTO_CHAT_MESSAGES
    AUTO_CHAT_MESSAGES.append(message)
    await save_auto_chat_config()

    embed = create_embed(
        title="✅ Message Added",
        description=f"Added message to auto-chat list.",
        color=discord.Color.green(),
        message_type="general",
        fields=[
            ("📝 Message", message, False),
            ("📊 Total Messages", str(len(AUTO_CHAT_MESSAGES)), True)
        ]
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)


async def remove_auto_chat_message_command(interaction: discord.Interaction, index: int):
    """Remove a message from the auto-chat list by index"""
    if not ENABLE_AUTO_CHAT:
        await interaction.response.send_message("Auto-chat system is disabled.", ephemeral=True)
        return

    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can remove auto-chat messages.", ephemeral=True)
        return

    global AUTO_CHAT_MESSAGES

    if index < 1 or index > len(AUTO_CHAT_MESSAGES):
        await interaction.response.send_message(f"Invalid index. Please provide a number between 1 and {len(AUTO_CHAT_MESSAGES)}.", ephemeral=True)
        return

    removed_message = AUTO_CHAT_MESSAGES.pop(index - 1)
    await save_auto_chat_config()

    embed = create_embed(
        title="✅ Message Removed",
        description=f"Removed message from auto-chat list.",
        color=discord.Color.green(),
        message_type="general",
        fields=[
            ("📝 Removed Message", removed_message, False),
            ("📊 Total Messages", str(len(AUTO_CHAT_MESSAGES)), True)
        ]
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)


async def list_auto_chat_messages_command(interaction: discord.Interaction):
    """List all auto-chat messages"""
    if not ENABLE_AUTO_CHAT:
        await interaction.response.send_message("Auto-chat system is disabled.", ephemeral=True)
        return

    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can list auto-chat messages.", ephemeral=True)
        return

    if not AUTO_CHAT_MESSAGES:
        await interaction.response.send_message("No auto-chat messages configured.", ephemeral=True)
        return

    # Create a list of messages with indices
    message_list = "\n".join([f"{i+1}. {msg}" for i, msg in enumerate(AUTO_CHAT_MESSAGES)])

    embed = create_embed(
        title="📋 Auto-Chat Messages",
        description=f"Total: {len(AUTO_CHAT_MESSAGES)} messages",
        color=discord.Color.blue(),
        message_type="general"
    )

    # Add messages as field (truncated if too long)
    embed.add_field(name="Messages", value=message_list[:1024] if len(message_list) > 1024 else message_list, inline=False)

    await interaction.response.send_message(embed=embed, ephemeral=True)


async def auto_chat_config_command(interaction: discord.Interaction):
    """View auto-chat configuration"""
    if not ENABLE_AUTO_CHAT:
        await interaction.response.send_message("Auto-chat system is disabled.", ephemeral=True)
        return

    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can view auto-chat configuration.", ephemeral=True)
        return

    embed = create_embed(
        title="⚙️ Auto-Chat Configuration",
        description="Current auto-chat settings",
        color=discord.Color.blue(),
        message_type="general",
        fields=[
            ("📊 Status", "Enabled" if AUTO_CHAT_ENABLED else "Disabled", True),
            ("📺 Channel", f"<#{AUTO_CHAT_CHANNEL_ID}>" if AUTO_CHAT_CHANNEL_ID else "Not set", True),
            ("⏱️ Interval", f"{AUTO_CHAT_INTERVAL} minutes", True),
            ("📝 Total Messages", str(len(AUTO_CHAT_MESSAGES)), True),
            ("🕐 Last Sent", LAST_SENT_MESSAGE.strftime("%Y-%m-%d %H:%M:%S UTC") if LAST_SENT_MESSAGE else "Never", True)
        ]
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)


async def reset_auto_chat_messages_command(interaction: discord.Interaction):
    """Reset auto-chat messages to default"""
    if not ENABLE_AUTO_CHAT:
        await interaction.response.send_message("Auto-chat system is disabled.", ephemeral=True)
        return

    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can reset auto-chat messages.", ephemeral=True)
        return

    global AUTO_CHAT_MESSAGES
    AUTO_CHAT_MESSAGES = DEFAULT_AUTO_CHAT_MESSAGES.copy()
    await save_auto_chat_config()

    embed = create_embed(
        title="✅ Messages Reset",
        description=f"Reset to default messages ({len(DEFAULT_AUTO_CHAT_MESSAGES)} messages).",
        color=discord.Color.green(),
        message_type="general"
    )
    await interaction.response.send_message(embed=embed, ephemeral=True)
