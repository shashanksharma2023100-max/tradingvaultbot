"""
New Bot Configuration - Driven by Web Panel/Firebase
This module replaces traditional .env with web-panel-driven configuration.
All settings are fetched from Firebase at bot startup and can be updated
via the web panel without restarting the bot.
"""

import sys
import os

# Add web panel to path
sys.path.insert(0, os.path.dirname(__file__))

from web_panel.app import fetch_config_from_firebase

# Cache for configuration
_config_cache = None

def get_config():
    """Get the full configuration dictionary from Firebase web panel."""
    global _config_cache
    if _config_cache is None:
        _config_cache = fetch_config_from_firebase()
    return _config_cache

def get(key, default=None):
    """Get a specific config value by key."""
    config = get()
    return config.get(key, default)

def reload_config():
    """Reload config from Firebase (useful after web panel updates)."""
    global _config_cache
    _config_cache = fetch_config_from_firebase()
    return _config_cache

# === DEFAULT CONFIG VALUES (overridden by Firebase at startup) ===

# Bot Settings
DEFAULT_PREFIX = '/'
DEFAULT_TOKEN = ''

# Feature Toggles (can be changed via web panel)
DEFAULT_FEATURE_TOGGLES = {
    'tickets': True,
    'purchases': True,
    'giveaways': True,
    'welcomer': True,
    'invite_tracker': True,
    'vouch': True,
    'payments': True,
    'auto_chat': False,
    'serverinfo': True,
    'userinfo': True,
    ' eightball': True,
    'poll': True,
    'suggest': True,
}

# Ticket System Defaults
DEFAULT_TICKET_CONFIG = {
    'categories': ['General Support', 'Claim Giveaway', 'Enquiry'],
    'default_priority': 'Medium',
    'ticket_color': '#4f46e5',
    'category_colors': {
        'General Support': '#6366f1',
        'Claim Giveaway': '#10b981',
        'Enquiry': '#f59e0b',
    },
    'transcript_enabled': True,
    'auto_close_minutes': 60,
}

# Payment System Defaults
DEFAULT_PAYMENT_CONFIG = {
    'inr_wallet_address': '',
    'ltc_wallet_address': '',
    'preset_amounts': [],
    'qr_code_dir': 'data_files/upi_qr_codes',
    'ltc_qr_code_dir': 'data_files/ltc_qr_codes',
}

# Store System Defaults
DEFAULT_STORE_CONFIG = {
    'items': [],
    'categories': ['Capes', 'Minecraft Accounts', 'Discord Nitro', 'Boosts', 'Decorations'],
    'default_color': '#4f46e5',
}

# Welcomer Defaults
DEFAULT_WELCOMER_CONFIG = {
    'enabled': True,
    'channel_id': None,
    'welcome_message': 'Welcome to the server, {member.mention}! 🎉',
    'goodbye_message': 'Goodbye, {member.mention}. We will miss you! 👋',
    'role_assignment': [],
}

# Giveaway Defaults
DEFAULT_GIVEAWAY_CONFIG = {
    'default_duration_hours': 24,
    'required_roles': [],
    'announcement_channel': None,
}

# Invite Tracker Defaults
DEFAULT_INVITE_CONFIG = {
    'leaderboard_channel': None,
    'top_invitees_role': None,
    'top_invitees_limit': 10,
}

# Vouch System Defaults
DEFAULT_VOUCH_CONFIG = {
    'enabled': True,
    'rating_channel': None,
    'leaderboard_channel': None,
    'min_rating': 1,
    'max_rating': 5,
}

# Auto-Chatter Defaults
DEFAULT_AUTO_CHAT_CONFIG = {
    'enabled': False,
    'channel_id': None,
    'messages': ['Welcome!', 'Enjoy your stay!', 'Check the rules!'],
    'interval_minutes': 30,
}

# Server Info Defaults
DEFAULT_SERVERINFO_CONFIG = {
    'show_boost': True,
    'show_verification': True,
    'show_region': True,
}

# Utility Defaults
DEFAULT_UTILS_CONFIG = {
    'eightball_responses': [
        'Yes, definitely.',
        'It is certain.',
        'Without a doubt.',
        'Yes, absolutely.',
        'You may rely on it.',
        'As I see it, yes.',
        'Most likely.',
        'Outlook good.',
        'Yes.',
        'Signs point to yes.',
        'Reply hazy, try again.',
        'Ask again later.',
        'Better not tell you now.',
        'Cannot predict now.',
        'Concentrate and ask again.',
        "Don't count on it.",
        'My reply is no.',
        'My sources say no.',
        'Outlook not so good.',
        'Very doubtful.',
    ]
}

# Initialize configuration - fetch from Firebase at import time
def init_config():
    """Initialize configuration from Firebase web panel.
    
    This should be called once at bot startup. It merges the Firebase config
    with defaults, ensuring all values are available via get() and get_config().
    """
    global _config_cache
    try:
        firebase_config = fetch_config_from_firebase()
        _config_cache = firebase_config
        print(f'📋 Configuration loaded from Firebase Web Panel')
        # Print a few key values for debugging
        print(f'   Prefix: {firebase_config.get("prefix", DEFAULT_PREFIX)}')
        print(f'   Tickets enabled: {firebase_config.get("feature_toggles", {}).get("tickets", True)}')
    except Exception as e:
        print(f'⚠️ Warning: Could not fetch config from Firebase, using defaults: {e}')
        _config_cache = {
            'prefix': DEFAULT_PREFIX,
            'feature_toggles': DEFAULT_FEATURE_TOGGLES,
            'ticket_config': DEFAULT_TICKET_CONFIG,
            'payment_config': DEFAULT_PAYMENT_CONFIG,
            'store_config': DEFAULT_STORE_CONFIG,
            'welcomer_config': DEFAULT_WELCOMER_CONFIG,
            'giveaway_config': DEFAULT_GIVEAWAY_CONFIG,
            'invite_config': DEFAULT_INVITE_CONFIG,
            'vouch_config': DEFAULT_VOUCH_CONFIG,
            'auto_chat_config': DEFAULT_AUTO_CHAT_CONFIG,
            'serverinfo_config': DEFAULT_SERVERINFO_CONFIG,
            'utils_config': DEFAULT_UTILS_CONFIG,
        }

# Auto-initialize on import
init_config()

# Export commonly used config getters for convenience
def get_ticket_config():
    """Get ticket system configuration."""
    return get().get('ticket_config', DEFAULT_TICKET_CONFIG)

def get_payment_config():
    """Get payment system configuration."""
    return get().get('payment_config', DEFAULT_PAYMENT_CONFIG)

def get_store_config():
    """Get store system configuration."""
    return get().get('store_config', DEFAULT_STORE_CONFIG)

def get_welcomer_config():
    """Get welcomer system configuration."""
    return get().get('welcomer_config', DEFAULT_WELCOMER_CONFIG)

def get_giveaway_config():
    """Get giveaway system configuration."""
    return get().get('giveaway_config', DEFAULT_GIVEAWAY_CONFIG)

def get_invite_config():
    """Get invite tracker configuration."""
    return get().get('invite_config', DEFAULT_INVITE_CONFIG)

def get_vouch_config():
    """Get vouch system configuration."""
    return get().get('vouch_config', DEFAULT_VOUCH_CONFIG)

def get_auto_chat_config():
    """Get auto-chat configuration."""
    return get().get('auto_chat_config', DEFAULT_AUTO_CHAT_CONFIG)

def get_serverinfo_config():
    """Get server info configuration."""
    return get().get('serverinfo_config', DEFAULT_SERVERINFO_CONFIG)

def get_utils_config():
    """Get utilities configuration."""
    return get().get('utils_config', DEFAULT_UTILS_CONFIG)