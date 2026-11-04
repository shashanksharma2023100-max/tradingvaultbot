"""
Member Count Voice Channel System
Creates and updates a voice channel showing total member count
"""
import discord
import asyncio
from datetime import datetime, timezone
from config import SUPPORT_ROLE_ID
from utilities.logger import bot_logger


# Member count configuration
MEMBER_COUNT_ENABLED = False
MEMBER_COUNT_CHANNEL_ID = 0
MEMBER_COUNT_CHANNEL_NAME = "👥 Members: {count}"
MEMBER_COUNT_UPDATE_INTERVAL = 300  # 5 minutes


async def load_member_count_config():
    """Load member count configuration from Firebase"""
    global MEMBER_COUNT_ENABLED, MEMBER_COUNT_CHANNEL_ID, MEMBER_COUNT_CHANNEL_NAME, MEMBER_COUNT_UPDATE_INTERVAL
    try:
        from firebase_client import get_document
        config = await get_document("config", "member_count")
        if config:
            MEMBER_COUNT_ENABLED = config.get("enabled", False)
            MEMBER_COUNT_CHANNEL_ID = config.get("channel_id", 0)
            MEMBER_COUNT_CHANNEL_NAME = config.get("channel_name", "👥 Members: {count}")
            MEMBER_COUNT_UPDATE_INTERVAL = config.get("update_interval", 300)
            bot_logger.info(f"Loaded member count config: enabled={MEMBER_COUNT_ENABLED}, channel={MEMBER_COUNT_CHANNEL_ID}")
    except Exception as e:
        bot_logger.error(f"Error loading member count config: {e}")


async def save_member_count_config():
    """Save member count configuration to Firebase"""
    global MEMBER_COUNT_ENABLED, MEMBER_COUNT_CHANNEL_ID, MEMBER_COUNT_CHANNEL_NAME, MEMBER_COUNT_UPDATE_INTERVAL
    try:
        from firebase_client import set_document
        config = {
            "enabled": MEMBER_COUNT_ENABLED,
            "channel_id": MEMBER_COUNT_CHANNEL_ID,
            "channel_name": MEMBER_COUNT_CHANNEL_NAME,
            "update_interval": MEMBER_COUNT_UPDATE_INTERVAL
        }
        await set_document("config", "member_count", config)
        bot_logger.info("Saved member count config to Firebase")
    except Exception as e:
        bot_logger.error(f"Error saving member count config: {e}")


async def create_member_count_channel(guild):
    """Create member count voice channel at the top of the channel list"""
    try:
        # Create channel at the top (position 0)
        channel_name = MEMBER_COUNT_CHANNEL_NAME.format(count=guild.member_count)
        channel = await guild.create_voice_channel(
            name=channel_name,
            position=0
        )
        global MEMBER_COUNT_CHANNEL_ID
        MEMBER_COUNT_CHANNEL_ID = channel.id
        await save_member_count_config()
        bot_logger.info(f"Created member count channel: {channel.name} (ID: {channel.id})")
        return channel
    except discord.Forbidden:
        bot_logger.error("Missing permissions to create voice channel")
        return None
    except Exception as e:
        bot_logger.error(f"Error creating member count channel: {e}")
        return None


async def update_member_count_channel(guild):
    """Update member count voice channel name"""
    if not MEMBER_COUNT_ENABLED or MEMBER_COUNT_CHANNEL_ID == 0:
        return

    try:
        channel = guild.get_channel(MEMBER_COUNT_CHANNEL_ID)
        if not channel:
            # Channel doesn't exist, try to create it
            bot_logger.warning("Member count channel not found, creating new one")
            await create_member_count_channel(guild)
            return

        # Update channel name with current member count
        new_name = MEMBER_COUNT_CHANNEL_NAME.format(count=guild.member_count)
        if channel.name != new_name:
            await channel.edit(name=new_name)
            bot_logger.info(f"Updated member count channel: {new_name}")
    except discord.Forbidden:
        bot_logger.error("Missing permissions to edit voice channel")
    except Exception as e:
        bot_logger.error(f"Error updating member count channel: {e}")


async def member_count_updater(guild):
    """Background task to update member count channel"""
    while True:
        try:
            if MEMBER_COUNT_ENABLED:
                await update_member_count_channel(guild)
            await asyncio.sleep(MEMBER_COUNT_UPDATE_INTERVAL)
        except Exception as e:
            bot_logger.error(f"Error in member count updater: {e}")
            await asyncio.sleep(60)  # Wait 1 minute before retrying


async def toggle_member_count_command(interaction: discord.Interaction):
    """Toggle member count channel on/off"""
    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can toggle member count.", ephemeral=True)
        return

    global MEMBER_COUNT_ENABLED
    MEMBER_COUNT_ENABLED = not MEMBER_COUNT_ENABLED
    await save_member_count_config()

    if MEMBER_COUNT_ENABLED:
        # Create or update channel
        await create_member_count_channel(interaction.guild)
    else:
        # Delete channel if exists
        if MEMBER_COUNT_CHANNEL_ID:
            channel = interaction.guild.get_channel(MEMBER_COUNT_CHANNEL_ID)
            if channel:
                await channel.delete()
                MEMBER_COUNT_CHANNEL_ID = 0
                await save_member_count_config()

    status = "enabled" if MEMBER_COUNT_ENABLED else "disabled"
    await interaction.response.send_message(f"Member count channel {status}.", ephemeral=True)


async def set_member_count_channel_command(interaction: discord.Interaction, channel: discord.VoiceChannel):
    """Set the member count voice channel"""
    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can set member count channel.", ephemeral=True)
        return

    global MEMBER_COUNT_CHANNEL_ID
    MEMBER_COUNT_CHANNEL_ID = channel.id
    await save_member_count_config()

    # Update the channel name immediately
    await update_member_count_channel(interaction.guild)

    await interaction.response.send_message(f"Member count channel set to {channel.mention}.", ephemeral=True)


async def set_member_count_name_command(interaction: discord.Interaction, name: str):
    """Set the member count channel name template"""
    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can set member count name.", ephemeral=True)
        return

    if "{count}" not in name:
        await interaction.response.send_message("Name must include {count} placeholder.", ephemeral=True)
        return

    global MEMBER_COUNT_CHANNEL_NAME
    MEMBER_COUNT_CHANNEL_NAME = name
    await save_member_count_config()

    # Update the channel immediately
    await update_member_count_channel(interaction.guild)

    await interaction.response.send_message(f"Member count name template set to: {name}", ephemeral=True)
