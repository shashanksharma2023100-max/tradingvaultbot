"""
Giveaway system module - Full giveaway hosting functionality
"""
import discord
from discord import app_commands
from datetime import datetime, timezone, timedelta
import random
import json
import os
import asyncio
from config import SUPPORT_ROLE_ID, BANNER_URL, GIVEAWAY_BANNER_URL, GIVEAWAY_ALWAYS_SHOW_BANNER, get_data_dir
from utilities.embed_utils import create_embed


async def load_giveaways():
    """Load giveaways from Firebase"""
    try:
        from firebase_client import get_giveaways
        return await get_giveaways()
    except Exception as e:
        print(f"Error loading giveaways from Firebase: {e}")
        return {}


def save_giveaways(giveaways):
    """Save giveaways to Firebase (deprecated - use save_giveaway instead)"""
    # This function is kept for compatibility but shouldn't be used
    pass


async def save_giveaway(giveaway_id, data):
    """Save a single giveaway to Firebase"""
    try:
        from firebase_client import set_giveaway
        await set_giveaway(giveaway_id, data)
    except Exception as e:
        print(f"Error saving giveaway to Firebase: {e}")


# In-memory giveaway storage (loaded from Firebase)
GIVEAWAYS = {}

# Counter for generating unique IDs
GIVEAWAY_COUNTER = 0


def generate_giveaway_id():
    """Generate a unique giveaway ID"""
    global GIVEAWAY_COUNTER
    GIVEAWAY_COUNTER += 1
    return f"G{GIVEAWAY_COUNTER:04d}"  # Format: G0001, G0002, etc.


def initialize_counter():
    """Initialize counter based on existing giveaways"""
    global GIVEAWAY_COUNTER
    for giveaway_id in GIVEAWAYS.keys():
        if giveaway_id.startswith("G"):
            try:
                num = int(giveaway_id[1:])
                if num > GIVEAWAY_COUNTER:
                    GIVEAWAY_COUNTER = num
            except ValueError:
                pass


# Initialize counter on load
initialize_counter()


class GiveawayModal(discord.ui.Modal, title="Create Giveaway"):
    prize = discord.ui.TextInput(
        label="Prize",
        placeholder="What are you giving away?",
        max_length=100,
        required=True
    )

    winners_count = discord.ui.TextInput(
        label="Number of Winners",
        placeholder="e.g., 1",
        max_length=5,
        required=True
    )

    duration = discord.ui.TextInput(
        label="Duration (in minutes)",
        placeholder="e.g., 60 for 1 hour",
        max_length=10,
        required=True
    )

    description = discord.ui.TextInput(
        label="Description (optional)",
        style=discord.TextStyle.long,
        placeholder="Additional details about the giveaway...",
        max_length=500,
        required=False
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        await create_giveaway(
            interaction,
            self.prize.value,
            self.winners_count.value,
            self.duration.value,
            self.description.value,
            "0"  # Regular giveaway has no invite requirement
        )


class InviteGiveawayModal(discord.ui.Modal, title="Create Invite-Based Giveaway"):
    prize = discord.ui.TextInput(
        label="Prize",
        placeholder="What are you giving away?",
        max_length=100,
        required=True
    )

    winners_count = discord.ui.TextInput(
        label="Number of Winners",
        placeholder="e.g., 1",
        max_length=5,
        required=True
    )

    duration = discord.ui.TextInput(
        label="Duration (in minutes)",
        placeholder="e.g., 60 for 1 hour",
        max_length=10,
        required=True
    )

    required_invites = discord.ui.TextInput(
        label="Required Invites",
        placeholder="e.g., 5",
        max_length=5,
        required=True
    )

    description = discord.ui.TextInput(
        label="Description (optional)",
        style=discord.TextStyle.long,
        placeholder="Additional details about the giveaway...",
        max_length=500,
        required=False
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        await create_giveaway(
            interaction,
            self.prize.value,
            self.winners_count.value,
            self.duration.value,
            self.description.value,
            self.required_invites.value
        )


class GiveawayView(discord.ui.View):
    def __init__(self, giveaway_id: str):
        super().__init__(timeout=None)
        self.giveaway_id = giveaway_id
        # Create unique custom_id for this giveaway
        self.enter_button = discord.ui.Button(
            label="🎉 Enter Giveaway", 
            style=discord.ButtonStyle.green, 
            custom_id=f"giveaway_enter_{giveaway_id}"
        )
        self.enter_button.callback = self.enter_giveaway
        self.add_item(self.enter_button)
        
        # Add participants button
        self.participants_button = discord.ui.Button(
            label="👥 View Participants",
            style=discord.ButtonStyle.blurple,
            custom_id=f"giveaway_participants_{giveaway_id}"
        )
        self.participants_button.callback = self.view_participants
        self.add_item(self.participants_button)

    async def enter_giveaway(self, interaction: discord.Interaction):
        await enter_giveaway(interaction, self.giveaway_id)
    
    async def view_participants(self, interaction: discord.Interaction):
        await show_participants(interaction, self.giveaway_id)


async def create_giveaway(interaction: discord.Interaction, prize: str, winners_count: str, duration: str, description: str = None, required_invites: str = "0"):
    """Create a new giveaway"""
    try:
        winners_count = int(winners_count)
        duration_minutes = int(duration)
        required_invites_int = int(required_invites) if required_invites else 0
    except ValueError:
        await interaction.followup.send("Invalid winners count, duration, or required invites. Please use numbers.", ephemeral=True)
        return

    if winners_count < 1:
        await interaction.followup.send("Winners count must be at least 1.", ephemeral=True)
        return

    if duration_minutes < 1:
        await interaction.followup.send("Duration must be at least 1 minute.", ephemeral=True)
        return

    if required_invites_int < 0:
        await interaction.followup.send("Required invites cannot be negative.", ephemeral=True)
        return

    end_time = datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)
    giveaway_id = generate_giveaway_id()

    # Determine giveaway type
    giveaway_type = "invite-based" if required_invites_int > 0 else "regular"

    GIVEAWAYS[giveaway_id] = {
        "giveaway_id": giveaway_id,
        "prize": prize,
        "winners_count": winners_count,
        "end_time": end_time.isoformat(),  # Store as ISO string for JSON serialization
        "description": description,
        "host": interaction.user.id,
        "channel": interaction.channel.id,
        "participants": [],
        "message_id": None,
        "ended": False,
        "required_invites": required_invites_int,
        "requirement_met": {},  # Track which participants meet the requirement
        "giveaway_type": giveaway_type
    }
    
    # Save to Firebase
    await save_giveaway(giveaway_id, GIVEAWAYS[giveaway_id])

    # Build description
    desc = f"**Prize:** {prize}\n**Winners:** {winners_count}\n**Ends:** <t:{int(end_time.timestamp())}:R>\n**Hosted by:** {interaction.user.mention}"
    
    if required_invites_int > 0:
        desc += f"\n**Requirement:** {required_invites_int} invites (accounts >10 days old)"

    embed = create_embed(
        title="🎉 GIVEAWAY TIME! 🎉",
        description=desc,
        color=discord.Color.from_rgb(0, 255, 255),  # Aqua #00FFFF
        message_type="general",
        show_banner=GIVEAWAY_ALWAYS_SHOW_BANNER,  # Use configurable banner setting
        fields=[
            ("Giveaway ID", f"`{giveaway_id}`", True),
            ("Participants", "0", True),
            ("Status", "🟢 Active", True)
        ]
    )

    if description:
        embed.add_field(name="Description", value=description, inline=False)
    
    # Add giveaway-specific banner image if configured
    if GIVEAWAY_BANNER_URL:
        embed.set_image(url=GIVEAWAY_BANNER_URL)

    view = GiveawayView(giveaway_id)
    message = await interaction.channel.send(embed=embed, view=view)
    
    GIVEAWAYS[giveaway_id]["message_id"] = message.id
    await save_giveaway(giveaway_id, GIVEAWAYS[giveaway_id])

    await interaction.followup.send(f"Giveaway created successfully! Ends in {duration_minutes} minutes.", ephemeral=True)


async def get_valid_invite_count(user_id: int, guild: discord.Guild) -> tuple[int, int]:
    """
    Get the count of valid invites (accounts >10 days old) and total invites
    Returns: (valid_invites, total_invites)
    """
    try:
        from firebase_client import get_invites
        invites_data = await get_invites()
        
        user_id_str = str(user_id)
        guild_id_str = str(guild.id)
        
        # Check if guild exists in invite data
        if guild_id_str not in invites_data:
            return 0, 0
        
        # Check if user exists in guild's invite data
        if user_id_str not in invites_data[guild_id_str].get("invites", {}):
            return 0, 0
        
        user_invite_data = invites_data[guild_id_str]["invites"][user_id_str]
        total_invites = user_invite_data.get("total_invites", 0)
        
        # Check account ages of all members in the guild to find who this user invited
        # by checking the members data
        valid_invites = 0
        members_data = invites_data[guild_id_str].get("members", {})
        
        for member_id_str, member_data in members_data.items():
            if member_data.get("inviter_id") == user_id_str:
                # This member was invited by the user
                member = guild.get_member(int(member_id_str))
                if member:
                    # Check if account is older than 10 days
                    account_age = datetime.now(timezone.utc) - member.created_at
                    if account_age.days >= 10:
                        valid_invites += 1
        
        return valid_invites, total_invites
    except Exception as e:
        print(f"Error getting invite count: {e}")
        import traceback
        traceback.print_exc()
        return 0, 0


async def enter_giveaway(interaction: discord.Interaction, giveaway_id: str):
    """Enter a giveaway"""
    if giveaway_id not in GIVEAWAYS:
        await interaction.response.send_message("This giveaway no longer exists.", ephemeral=True)
        return

    giveaway = GIVEAWAYS[giveaway_id]

    if giveaway.get("ended", False):
        await interaction.response.send_message("This giveaway has already ended.", ephemeral=True)
        return

    # Parse end_time from ISO string
    end_time = datetime.fromisoformat(giveaway["end_time"])
    if datetime.now(timezone.utc) > end_time:
        # Will be handled by the giveaway checker
        await interaction.response.send_message("This giveaway has ended.", ephemeral=True)
        return

    if interaction.user.id in giveaway.get("participants", []):
        await interaction.response.send_message("You have already entered this giveaway!", ephemeral=True)
        return

    # Check invite requirement if set
    required_invites = giveaway.get("required_invites", 0)
    if required_invites > 0:
        valid_invites, total_invites = await get_valid_invite_count(interaction.user.id, interaction.guild)
        
        if valid_invites < required_invites:
            await interaction.response.send_message(
                f"You need at least {required_invites} valid invites (accounts >10 days old) to enter this giveaway. "
                f"You currently have {valid_invites} valid invites (total: {total_invites}).",
                ephemeral=True
            )
            return

    if "participants" not in giveaway:
        giveaway["participants"] = []
    giveaway["participants"].append(interaction.user.id)
    
    # Store participant name for display
    if "participant_names" not in giveaway:
        giveaway["participant_names"] = {}
    giveaway["participant_names"][str(interaction.user.id)] = f"{interaction.user.name}#{interaction.user.discriminator}"
    
    # Track if requirement is met
    if required_invites > 0:
        if "requirement_met" not in giveaway:
            giveaway["requirement_met"] = {}
        valid_invites, _ = await get_valid_invite_count(interaction.user.id, interaction.guild)
        giveaway["requirement_met"][str(interaction.user.id)] = valid_invites >= required_invites
    
    await save_giveaway(giveaway_id, giveaway)

    # Update the embed
    channel_id = giveaway.get("channel") or giveaway.get("channel_id")
    if not channel_id:
        await interaction.response.send_message("✅ You have entered the giveaway!", ephemeral=True)
        return
    
    channel = interaction.guild.get_channel(channel_id)
    if not channel:
        await interaction.response.send_message("✅ You have entered the giveaway!", ephemeral=True)
        return
    
    message = await channel.fetch_message(giveaway["message_id"])
    
    embed = message.embeds[0]
    # Find and update the Participants field (it's at index 1)
    embed.set_field_at(1, name="Participants", value=str(len(giveaway["participants"])), inline=True)
    
    # Update view to keep both buttons
    view = GiveawayView(giveaway_id)
    await message.edit(embed=embed, view=view)

    await interaction.response.send_message("You have successfully entered the giveaway! 🎉", ephemeral=True)


async def show_participants(interaction: discord.Interaction, giveaway_id: str):
    """Show participants of a giveaway"""
    if giveaway_id not in GIVEAWAYS:
        await interaction.response.send_message("This giveaway no longer exists.", ephemeral=True)
        return

    giveaway = GIVEAWAYS[giveaway_id]
    
    participants = giveaway.get("participants", [])
    if not participants:
        await interaction.response.send_message("No participants yet in this giveaway!", ephemeral=True)
        return
    
    # Get participant names from stored data or fallback to mentions
    participant_names = []
    for participant_id in participants:
        if "participant_names" in giveaway and str(participant_id) in giveaway["participant_names"]:
            participant_names.append(f"• {giveaway['participant_names'][str(participant_id)]}")
        else:
            # Fallback to mention if name not stored
            participant_names.append(f"• <@{participant_id}>")
    
    # Create embed with participants list
    description = f"**Total Participants:** {len(participants)}\n\n"
    description += "\n".join(participant_names)
    
    # Add requirement info if applicable
    if giveaway.get("required_invites", 0) > 0:
        eligible_count = len([p for p in participants if giveaway.get("requirement_met", {}).get(str(p), False)])
        description += f"\n\n**Eligible Participants:** {eligible_count}/{len(participants)}"
    
    embed = create_embed(
        title=f"👥 Participants - {giveaway['prize']}",
        description=description,
        color=discord.Color.from_rgb(0, 255, 255),  # Aqua #00FFFF
        message_type="general"
    )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)


async def end_giveaway_logic(giveaway_id: str, bot):
    """End a giveaway and pick winners"""
    if giveaway_id not in GIVEAWAYS:
        return

    giveaway = GIVEAWAYS[giveaway_id]
    giveaway["ended"] = True
    await save_giveaway(giveaway_id, giveaway)

    channel_id = giveaway.get("channel") or giveaway.get("channel_id")
    if not channel_id:
        return
    
    channel = bot.get_channel(channel_id)
    if not channel:
        return

    message_id = giveaway.get("message_id")
    if not message_id:
        return
    
    message = await channel.fetch_message(message_id)
    
    # Filter participants based on invite requirement
    required_invites = giveaway.get("required_invites", 0)
    eligible_participants = []
    participants = giveaway.get("participants", [])
    
    if required_invites > 0:
        # Only include participants who meet the invite requirement
        if "requirement_met" not in giveaway:
            giveaway["requirement_met"] = {}
        
        for participant_id in participants:
            valid_invites, _ = await get_valid_invite_count(participant_id, channel.guild)
            if valid_invites >= required_invites:
                eligible_participants.append(participant_id)
            giveaway["requirement_met"][str(participant_id)] = valid_invites >= required_invites
    else:
        eligible_participants = participants
    
    await save_giveaway(giveaway_id, giveaway)
    
    if not eligible_participants:
        embed = create_embed(
            title="🎉 Giveaway Ended",
            description=f"**Prize:** {giveaway['prize']}\n\nNo eligible participants met the requirements! 😢",
            color=discord.Color.red(),
            message_type="general"
        )
        if required_invites > 0:
            embed.add_field(name="Requirement", value=f"{required_invites} invites (accounts >10 days old)", inline=False)
        if GIVEAWAY_BANNER_URL:
            embed.set_image(url=GIVEAWAY_BANNER_URL)
        await message.edit(embed=embed, view=None)
        from firebase_client import delete_giveaway
        await delete_giveaway(giveaway_id)
        del GIVEAWAYS[giveaway_id]
        return

    # Pick winners from eligible participants
    winners = random.sample(eligible_participants, min(giveaway["winners_count"], len(eligible_participants)))
    winner_mentions = [f"<@{winner_id}>" for winner_id in winners]

    embed = create_embed(
        title="🎉 Giveaway Ended",
        description=f"**Prize:** {giveaway['prize']}\n**Winners:** {', '.join(winner_mentions)}\n**Total Participants:** {len(giveaway['participants'])}\n**Eligible Participants:** {len(eligible_participants)}",
        color=discord.Color.green(),
        message_type="general"
    )
    
    if required_invites > 0:
        embed.add_field(name="Requirement", value=f"{required_invites} invites (accounts >10 days old)", inline=False)
    
    if GIVEAWAY_BANNER_URL:
        embed.set_image(url=GIVEAWAY_BANNER_URL)

    await message.edit(embed=embed, view=None)
    await channel.send(f"🎉 Congratulations {', '.join(winner_mentions)}! You won the giveaway: **{giveaway['prize']}**!")

    # Store ended giveaway for reroll functionality
    giveaway["ended_at"] = datetime.now(timezone.utc).isoformat()
    giveaway["winners"] = winners
    giveaway["eligible_participants"] = eligible_participants
    await save_giveaway(giveaway_id, giveaway)


async def check_giveaways(bot):
    """Check for ended giveaways and end them"""
    current_time = datetime.now(timezone.utc)
    to_end = []

    for giveaway_id, giveaway in GIVEAWAYS.items():
        if not giveaway.get("ended", False):
            # Parse end_time from ISO string
            end_time = datetime.fromisoformat(giveaway["end_time"])
            if current_time > end_time:
                to_end.append(giveaway_id)

    for giveaway_id in to_end:
        await end_giveaway_logic(giveaway_id, bot)


async def check_pending_giveaways(bot):
    """Check for pending giveaways from dashboard and post them"""
    to_post = []
    
    for giveaway_id, giveaway in GIVEAWAYS.items():
        if giveaway.get("pending_post", False) and not giveaway.get("message_id"):
            to_post.append(giveaway_id)
            print(f"Found pending giveaway: {giveaway_id}")
    
    if not to_post:
        return
    
    print(f"Processing {len(to_post)} pending giveaways")
    
    for giveaway_id in to_post:
        giveaway = GIVEAWAYS[giveaway_id]
        target_channel_id = giveaway.get("channel_id")
        
        print(f"Giveaway {giveaway_id} target channel: {target_channel_id}")
        
        if not target_channel_id:
            print(f"No channel_id for giveaway {giveaway_id}")
            continue
        
        # Convert to int if it's a string
        try:
            target_channel_id = int(target_channel_id)
        except (ValueError, TypeError):
            print(f"Invalid channel_id for giveaway {giveaway_id}: {target_channel_id}")
            continue
        
        channel = bot.get_channel(target_channel_id)
        if not channel:
            print(f"Could not find channel {target_channel_id} for giveaway {giveaway_id}")
            continue
        
        print(f"Found channel {channel.name} (ID: {channel.id})")
        
        # Build description
        winners_count = giveaway.get("winners_count", 1)
        desc = f"**Prize:** {giveaway['prize']}\n**Winners:** {winners_count}\n**Ends:** <t:{int(datetime.fromisoformat(giveaway['end_time']).timestamp())}:R>\n**Hosted by:** Dashboard"
        
        required_invites = giveaway.get("required_invites", 0)
        if required_invites > 0:
            desc += f"\n**Requirement:** {required_invites} invites (accounts >10 days old)"
        
        embed = create_embed(
            title="🎉 GIVEAWAY TIME! 🎉",
            description=desc,
            color=discord.Color.from_rgb(0, 255, 255),
            message_type="general",
            show_banner=GIVEAWAY_ALWAYS_SHOW_BANNER,
            fields=[
                ("Giveaway ID", f"`{giveaway_id}`", True),
                ("Winners", str(winners_count), True),
                ("Participants", "0", True),
                ("Status", "🟢 Active", True)
            ]
        )
        
        if giveaway.get("description"):
            embed.add_field(name="Description", value=giveaway['description'], inline=False)
        
        if GIVEAWAY_BANNER_URL:
            embed.set_image(url=GIVEAWAY_BANNER_URL)
        
        view = GiveawayView(giveaway_id)
        message = await channel.send(embed=embed, view=view)
        
        giveaway["message_id"] = message.id
        giveaway["pending_post"] = False
        await save_giveaway(giveaway_id, giveaway)
        print(f"✅ Posted giveaway {giveaway_id} to channel {target_channel_id}")


# Helper functions for commands
async def giveaway_command(interaction: discord.Interaction):
    """Create a regular giveaway (no invite requirement)"""
    modal = GiveawayModal()
    await interaction.response.send_modal(modal)


async def invitegiveaway_command(interaction: discord.Interaction):
    """Create an invite-based giveaway (requires invites)"""
    modal = InviteGiveawayModal()
    await interaction.response.send_modal(modal)


async def endgiveaway_command(interaction: discord.Interaction, giveaway_id: str):
    """End a giveaway manually"""
    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can end giveaways.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    # Find the giveaway by ID
    if giveaway_id in GIVEAWAYS:
        await end_giveaway_logic(giveaway_id, interaction.client)
        await interaction.followup.send(f"Giveaway `{giveaway_id}` ended successfully!", ephemeral=True)
    else:
        await interaction.followup.send(f"Giveaway `{giveaway_id}` not found.", ephemeral=True)


async def reroll_command(interaction: discord.Interaction, giveaway_id: str):
    """Reroll a giveaway winner"""
    is_staff = any(r.id == SUPPORT_ROLE_ID for r in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message("Only staff can reroll giveaways.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    # Find the giveaway by ID
    if giveaway_id not in GIVEAWAYS:
        await interaction.followup.send(f"Giveaway `{giveaway_id}` not found.", ephemeral=True)
        return

    giveaway = GIVEAWAYS[giveaway_id]
    
    if not giveaway.get("ended", False):
        await interaction.followup.send("This giveaway hasn't ended yet.", ephemeral=True)
        return
    
    participants = giveaway.get("participants", [])
    if not participants:
        await interaction.followup.send("No participants to reroll.", ephemeral=True)
        return
    
    # Remove previous winners from participants for reroll
    if "winners" in giveaway:
        available_participants = [p for p in participants if p not in giveaway["winners"]]
        if not available_participants:
            await interaction.followup.send("No other participants to reroll.", ephemeral=True)
            return
    else:
        available_participants = giveaway["participants"]
    
    # Pick new winner(s)
    new_winners = random.sample(available_participants, min(giveaway["winners_count"], len(available_participants)))
    winner_mentions = [f"<@{winner_id}>" for winner_id in new_winners]
    
    # Update winners
    giveaway["winners"] = new_winners
    await save_giveaway(giveaway_id, giveaway)
    
    # Send announcement
    channel = interaction.guild.get_channel(giveaway["channel"])
    await channel.send(f"🎉 Reroll! New winner(s): {', '.join(winner_mentions)} for **{giveaway['prize']}**!")
    
    await interaction.response.send_message(f"Giveaway `{giveaway_id}` rerolled successfully!", ephemeral=True)


async def listgiveaways_command(interaction: discord.Interaction):
    """List all giveaways"""
    if not GIVEAWAYS:
        await interaction.response.send_message("No giveaways found.", ephemeral=True)
        return
    
    active_giveaways = []
    ended_giveaways = []
    
    for giveaway_id, giveaway in GIVEAWAYS.items():
        is_ended = giveaway.get("ended", False)
        status = "🟢 Active" if not is_ended else "🔴 Ended"
        end_time = datetime.fromisoformat(giveaway["end_time"])
        time_remaining = f"<t:{int(end_time.timestamp())}:R>" if not is_ended else "Ended"
        
        giveaway_info = (
            f"**ID:** `{giveaway_id}`\n"
            f"**Prize:** {giveaway['prize']}\n"
            f"**Status:** {status}\n"
            f"**Ends:** {time_remaining}\n"
            f"**Participants:** {len(giveaway.get('participants', []))}\n"
        )
        
        if not is_ended:
            active_giveaways.append(giveaway_info)
        else:
            ended_giveaways.append(giveaway_info)
    
    description = ""
    
    if active_giveaways:
        description += "### 🟢 Active Giveaways\n\n"
        for info in active_giveaways:
            description += info + "\n"
    
    if ended_giveaways:
        description += "\n### 🔴 Ended Giveaways\n\n"
        for info in ended_giveaways:
            description += info + "\n"
    
    embed = create_embed(
        title="🎉 All Giveaways",
        description=description or "No giveaways found.",
        color=discord.Color.from_rgb(0, 255, 255),  # Aqua #00FFFF
        message_type="general"
    )
    
    await interaction.response.send_message(embed=embed, ephemeral=True)
