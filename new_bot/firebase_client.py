"""
New Bot Firebase Client
Handles Firebase Firestore initialization and configuration access.
Separate from the original bot's Firebase client - uses different collection path.
"""

import firebase_admin
from firebase_admin import firestore, credentials
import os
import logging

logger = logging.getLogger(__name__)

# Firebase initialization - uses separate service account or same project different collection
FIREBASE_SERVICE_ACCOUNT_PATH = os.path.join(
    os.path.dirname(__file__), 
    '..', 
    'new_bot_firebase_key.json'
)

# Global db instance
_db = None

def init_firebase():
    """Initialize Firebase connection for the new bot."""
    global _db
    
    try:
        if os.path.exists(FIREBASE_SERVICE_ACCOUNT_PATH):
            cred = credentials.Certificate(FIREBASE_SERVICE_ACCOUNT_PATH)
            firebase_admin.initialize_app(cred, name='new_bot')
            _db = firestore.client(app=firebase_admin.get_app('new_bot'))
            logger.info("✅ New Bot Firebase initialized successfully")
            
            # Test connection
            test_doc = _db.collection('new_bot_config').document('settings').get()
            logger.info("✅ Firebase connection test passed")
            
        else:
            logger.warning(
                f"⚠️ New Bot Firebase service account not found at: {FIREBASE_SERVICE_ACCOUNT_PATH}. "
                "Web panel and bot will use default configurations."
            )
            _db = None
            
    except Exception as e:
        logger.error(f"❌ Failed to initialize New Bot Firebase: {e}")
        _db = None

init_firebase()

def get_db():
    """Get the Firestore client instance."""
    return _db

def fetch_config():
    """Fetch complete configuration from Firebase."""
    try:
        if _db is None:
            return None
        
        doc_ref = _db.collection('new_bot_config').document('settings')
        doc = doc_ref.get()
        
        if doc.exists:
            return doc.to_dict()
        else:
            # Create default document
            defaults = get_default_config()
            doc_ref.set(defaults)
            return defaults
            
    except Exception as e:
        logger.error(f"Error fetching config from Firebase: {e}")
        return get_default_config()

def get_default_config():
    """Get default configuration structure."""
    return {
        'feature_toggles': {
            'tickets': True,
            'purchases': True,
            'giveaways': True,
            'welcomer': True,
            'invite_tracker': True,
            'vouch': True,
            'payments': True,
            'auto_chat': False,
            'serverinfo': True,
            'eightball': True,
            'poll': True,
            'suggest': True,
        },
        'ticket_config': {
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
        },
        'payment_config': {
            'inr_wallet_address': '',
            'ltc_wallet_address': '',
            'preset_amounts': [],
            'qr_code_dir': 'data_files/upi_qr_codes',
            'ltc_qr_code_dir': 'data_files/ltc_qr_codes',
        },
        'store_config': {
            'items': [],
            'categories': ['Capes', 'Minecraft Accounts', 'Discord Nitro', 'Boosts', 'Decorations'],
            'default_color': '#4f46e5',
        },
        'welcomer_config': {
            'enabled': True,
            'channel_id': None,
            'welcome_message': 'Welcome to the server, {member.mention}! 🎉',
            'goodbye_message': 'Goodbye, {member.mention}. We will miss you! 👋',
            'role_assignment': [],
        },
        'giveaway_config': {
            'default_duration_hours': 24,
            'required_roles': [],
            'announcement_channel': None,
        },
        'invite_config': {
            'leaderboard_channel': None,
            'top_invitees_role': None,
            'top_invitees_limit': 10,
        },
        'vouch_config': {
            'enabled': True,
            'rating_channel': None,
            'leaderboard_channel': None,
            'min_rating': 1,
            'max_rating': 5,
        },
        'auto_chat_config': {
            'enabled': False,
            'channel_id': None,
            'messages': ['Welcome!', 'Enjoy your stay!', 'Check the rules!'],
            'interval_minutes': 30,
        },
        'serverinfo_config': {
            'show_boost': True,
            'show_verification': True,
            'show_region': True,
        },
        'utils_config': {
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
    }

def save_config(config_dict):
    """Save complete configuration to Firebase."""
    try:
        if _db is None:
            logger.error("Firebase not initialized, cannot save config")
            return False
        
        doc_ref = _db.collection('new_bot_config').document('settings')
        doc_ref.set(config_dict)
        logger.info("✅ Configuration saved to Firebase")
        return True
        
    except Exception as e:
        logger.error(f"Error saving config to Firebase: {e}")
        return False

def increment_stat(stat_name):
    """Increment a statistic in Firebase."""
    try:
        if _db is None:
            return
        
        doc_ref = _db.collection('new_bot_config').document('stats')
        doc = doc_ref.get()
        
        if doc.exists:
            current = doc.to_dict().get(stat_name, 0)
            doc_ref.update({stat_name: current + 1})
        else:
            doc_ref.set({stat_name: 1})
            
    except Exception as e:
        logger.error(f"Error incrementing stat {stat_name}: {e}")