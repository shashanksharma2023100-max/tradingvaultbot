"""
New Bot Web Panel - Configuration Interface
A Flask-based web panel that allows full configuration of the Discord bot
through a browser interface. All settings are stored in Firebase Firestore
and loaded by the bot at startup.
"""

from flask import Flask, render_template, request, jsonify, send_file
import sys
import os

# Ensure UTF-8 output
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# Add new_bot directory to Python path for config import
sys.path.insert(0, os.path.dirname(__file__) + '/../')

from firebase_admin import firestore, credentials
import os
import json
from datetime import datetime

app = Flask(__name__)

# Firebase Configuration
# Initialize Firebase with service account
# The service account key should be placed in the project root or specified path
FIREBASE_SERVICE_ACCOUNT = os.path.join(os.path.dirname(__file__), '..', 'new_bot_firebase_key.json')

db = None
config_collection = 'new_bot_config'


def init_firebase():
    """Initialize Firebase connection."""
    global db
    try:
        if os.path.exists(FIREBASE_SERVICE_ACCOUNT):
            cred = credentials.Certificate(FIREBASE_SERVICE_ACCOUNT)
            firebase_admin.initialize_app(cred)
            db = firestore.client()
            return True
        else:
            return False
    except Exception as e:
        return False


def fetch_config_from_firebase():
    """Fetch all configuration from Firebase Firestore."""
    try:
        if db is None:
            # Return defaults if Firebase not initialized
            from config import init_config as default_init
            default_init()
            return {}

        doc_ref = db.collection(config_collection).document('settings')
        doc = doc_ref.get()

        if doc.exists:
            config = doc.to_dict()
            # Ensure all expected keys exist
            update_defaults(config)
            return config
        else:
            # Create document with defaults if it doesn't exist
            defaults = get_defaults()
            doc_ref.set(defaults)
            return defaults
    except Exception as e:
        print("Error fetching config from Firebase: " + str(e))
        from config import get_defaults as get_cfgs
        return get_cfgs()


def update_defaults(config):
    """Ensure all expected configuration keys exist with default values."""
    from config import (
        DEFAULT_FEATURE_TOGGLES, DEFAULT_TICKET_CONFIG, DEFAULT_PAYMENT_CONFIG,
        DEFAULT_STORE_CONFIG, DEFAULT_WELCOMER_CONFIG, DEFAULT_GIVEAWAY_CONFIG,
        DEFAULT_INVITE_CONFIG, DEFAULT_VOUCH_CONFIG, DEFAULT_AUTO_CHAT_CONFIG,
        DEFAULT_SERVERINFO_CONFIG, DEFAULT_UTILS_CONFIG
    )

    # Merge missing keys with defaults
    if 'feature_toggles' not in config:
        config['feature_toggles'] = DEFAULT_FEATURE_TOGGLES
    else:
        for key, default_val in DEFAULT_FEATURE_TOGGLES.items():
            if key not in config['feature_toggles']:
                config['feature_toggles'][key] = default_val

    if 'ticket_config' not in config:
        config['ticket_config'] = DEFAULT_TICKET_CONFIG
    else:
        tc = config['ticket_config']
        for key, default_val in DEFAULT_TICKET_CONFIG.items():
            if key not in tc:
                tc[key] = default_val

    if 'payment_config' not in config:
        config['payment_config'] = DEFAULT_PAYMENT_CONFIG
    else:
        pc = config['payment_config']
        for key, default_val in DEFAULT_PAYMENT_CONFIG.items():
            if key not in pc:
                pc[key] = default_val

    if 'store_config' not in config:
        config['store_config'] = DEFAULT_STORE_CONFIG
    else:
        sc = config['store_config']
        for key, default_val in DEFAULT_STORE_CONFIG.items():
            if key not in sc:
                sc[key] = default_val

    if 'welcomer_config' not in config:
        config['welcomer_config'] = DEFAULT_WELCOMER_CONFIG
    else:
        wc = config['welcomer_config']
        for key, default_val in DEFAULT_WELCOMER_CONFIG.items():
            if key not in wc:
                wc[key] = default_val

    if 'giveaway_config' not in config:
        config['giveaway_config'] = DEFAULT_GIVEAWAY_CONFIG
    else:
        gc = config['giveaway_config']
        for key, default_val in DEFAULT_GIVEAWAY_CONFIG.items():
            if key not in gc:
                gc[key] = default_val

    if 'invite_config' not in config:
        config['invite_config'] = DEFAULT_INVITE_CONFIG
    else:
        ic = config['invite_config']
        for key, default_val in DEFAULT_INVITE_CONFIG.items():
            if key not in ic:
                ic[key] = default_val

    if 'vouch_config' not in config:
        config['vouch_config'] = DEFAULT_VOUCH_CONFIG
    else:
        vc = config['vouch_config']
        for key, default_val in DEFAULT_VOUCH_CONFIG.items():
            if key not in vc:
                vc[key] = default_val

    if 'auto_chat_config' not in config:
        config['auto_chat_config'] = DEFAULT_AUTO_CHAT_CONFIG
    else:
        acc = config['auto_chat_config']
        for key, default_val in DEFAULT_AUTO_CHAT_CONFIG.items():
            if key not in acc:
                acc[key] = default_val

    if 'serverinfo_config' not in config:
        config['serverinfo_config'] = DEFAULT_SERVERINFO_CONFIG
    else:
        sc = config['serverinfo_config']
        for key, default_val in DEFAULT_SERVERINFO_CONFIG.items():
            if key not in sc:
                sc[key] = default_val

    if 'utils_config' not in config:
        config['utils_config'] = DEFAULT_UTILS_CONFIG
    else:
        uc = config['utils_config']
        for key, default_val in DEFAULT_UTILS_CONFIG.items():
            if key not in uc:
                uc[key] = default_val

    return config


def get_defaults():
    """Get all default configuration values."""
    from config import (
        DEFAULT_FEATURE_TOGGLES, DEFAULT_TICKET_CONFIG, DEFAULT_PAYMENT_CONFIG,
        DEFAULT_STORE_CONFIG, DEFAULT_WELCOMER_CONFIG, DEFAULT_GIVEAWAY_CONFIG,
        DEFAULT_INVITE_CONFIG, DEFAULT_VOUCH_CONFIG, DEFAULT_AUTO_CHAT_CONFIG,
        DEFAULT_SERVERINFO_CONFIG, DEFAULT_UTILS_CONFIG
    )
    return {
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


@app.route('/')
def index():
    """Main web panel dashboard."""
    config = fetch_config_from_firebase()
    return render_template('panel.html', config=config)


@app.route('/api/config', methods=['GET'])
def api_config():
    """API endpoint to get current configuration."""
    config = fetch_config_from_firebase()
    return jsonify(config)


@app.route('/api/config', methods=['POST'])
def api_config_save():
    """API endpoint to save configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No configuration data provided'}), 400

        # Validate basic structure
        if 'feature_toggles' not in new_config:
            return jsonify({'error': 'Missing feature_toggles'}), 400

        # Save to Firebase
        doc_ref = db.collection(config_collection).document('settings')
        doc_ref.set(new_config)

        print("Configuration saved via web panel (" + str(len(new_config)) + " sections)")

        return jsonify({
            'status': 'success',
            'message': 'Configuration saved successfully!',
            'saved_sections': list(new_config.keys())
        })
    except Exception as e:
        print("Error saving config: " + str(e))
        return jsonify({'error': str(e)}), 500


# === Specific System Configuration Endpoints ===

# Ticket System
@app.route('/api/ticket-config', methods=['GET'])
def api_ticket_config():
    """Get ticket system configuration."""
    config = fetch_config_from_firebase()
    tc = config.get('ticket_config', {})
    return jsonify(tc)


@app.route('/api/ticket-config', methods=['POST'])
def api_ticket_config_save():
    """Save ticket system configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No ticket config data'}), 400

        # Merge with existing ticket config
        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_tc = existing_config.get('ticket_config', {})

        # Update only provided fields
        if 'categories' in new_config:
            existing_tc['categories'] = new_config['categories']
        if 'default_priority' in new_config:
            existing_tc['default_priority'] = new_config['default_priority']
        if 'ticket_color' in new_config:
            existing_tc['ticket_color'] = new_config['ticket_color']
        if 'category_colors' in new_config:
            existing_tc['category_colors'] = new_config['category_colors']
        if 'transcript_enabled' in new_config:
            existing_tc['transcript_enabled'] = new_config['transcript_enabled']
        if 'auto_close_minutes' in new_config:
            existing_tc['auto_close_minutes'] = new_config['auto_close_minutes']

        # Save back
        existing_tc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'ticket_config': existing_tc})

        return jsonify({
            'status': 'success',
            'message': 'Ticket configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Payment System
@app.route('/api/payment-config', methods=['GET'])
def api_payment_config():
    """Get payment system configuration."""
    config = fetch_config_from_firebase()
    pc = config.get('payment_config', {})
    return jsonify(pc)


@app.route('/api/payment-config', methods=['POST'])
def api_payment_config_save():
    """Save payment system configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No payment config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_pc = existing_config.get('payment_config', {})

        if 'inr_wallet_address' in new_config:
            existing_pc['inr_wallet_address'] = new_config['inr_wallet_address']
        if 'ltc_wallet_address' in new_config:
            existing_pc['ltc_wallet_address'] = new_config['ltc_wallet_address']
        if 'preset_amounts' in new_config:
            existing_pc['preset_amounts'] = new_config['preset_amounts']
        if 'qr_code_dir' in new_config:
            existing_pc['qr_code_dir'] = new_config['qr_code_dir']
        if 'ltc_qr_code_dir' in new_config:
            existing_pc['ltc_qr_code_dir'] = new_config['ltc_qr_code_dir']

        existing_pc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'payment_config': existing_pc})

        return jsonify({
            'status': 'success',
            'message': 'Payment configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Store System
@app.route('/api/store-config', methods=['GET'])
def api_store_config():
    """Get store system configuration."""
    config = fetch_config_from_firebase()
    sc = config.get('store_config', {})
    return jsonify(sc)


@app.route('/api/store-config', methods=['POST'])
def api_store_config_save():
    """Save store system configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No store config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_sc = existing_config.get('store_config', {})

        if 'items' in new_config:
            existing_sc['items'] = new_config['items']
        if 'categories' in new_config:
            existing_sc['categories'] = new_config['categories']
        if 'default_color' in new_config:
            existing_sc['default_color'] = new_config['default_color']

        existing_sc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'store_config': existing_sc})

        return jsonify({
            'status': 'success',
            'message': 'Store configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Welcomer System
@app.route('/api/welcomer-config', methods=['GET'])
def api_welcomer_config():
    """Get welcomer system configuration."""
    config = fetch_config_from_firebase()
    wc = config.get('welcomer_config', {})
    return jsonify(wc)


@app.route('/api/welcomer-config', methods=['POST'])
def api_welcomer_config_save():
    """Save welcomer system configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No welcomer config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_wc = existing_config.get('welcomer_config', {})

        if 'enabled' in new_config:
            existing_wc['enabled'] = new_config['enabled']
        if 'channel_id' in new_config:
            existing_wc['channel_id'] = new_config['channel_id']
        if 'welcome_message' in new_config:
            existing_wc['welcome_message'] = new_config['welcome_message']
        if 'goodbye_message' in new_config:
            existing_wc['goodbye_message'] = new_config['goodbye_message']
        if 'role_assignment' in new_config:
            existing_wc['role_assignment'] = new_config['role_assignment']

        existing_wc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'welcomer_config': existing_wc})

        return jsonify({
            'status': 'success',
            'message': 'Welcomer configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Giveaway System
@app.route('/api/giveaway-config', methods=['GET'])
def api_giveaway_config():
    """Get giveaway system configuration."""
    config = fetch_config_from_firebase()
    gc = config.get('giveaway_config', {})
    return jsonify(gc)


@app.route('/api/giveaway-config', methods=['POST'])
def api_giveaway_config_save():
    """Save giveaway system configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No giveaway config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_gc = existing_config.get('giveaway_config', {})

        if 'default_duration_hours' in new_config:
            existing_gc['default_duration_hours'] = new_config['default_duration_hours']
        if 'required_roles' in new_config:
            existing_gc['required_roles'] = new_config['required_roles']
        if 'announcement_channel' in new_config:
            existing_gc['announcement_channel'] = new_config['announcement_channel']

        existing_gc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'giveaway_config': existing_gc})

        return jsonify({
            'status': 'success',
            'message': 'Giveaway configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Invite Tracker
@app.route('/api/invite-config', methods=['GET'])
def api_invite_config():
    """Get invite tracker configuration."""
    config = fetch_config_from_firebase()
    ic = config.get('invite_config', {})
    return jsonify(ic)


@app.route('/api/invite-config', methods=['POST'])
def api_invite_config_save():
    """Save invite tracker configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No invite config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_ic = existing_config.get('invite_config', {})

        if 'leaderboard_channel' in new_config:
            existing_ic['leaderboard_channel'] = new_config['leaderboard_channel']
        if 'top_invitees_role' in new_config:
            existing_ic['top_invitees_role'] = new_config['top_invitees_role']
        if 'top_invitees_limit' in new_config:
            existing_ic['top_invitees_limit'] = new_config['top_invitees_limit']

        existing_ic['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'invite_config': existing_ic})

        return jsonify({
            'status': 'success',
            'message': 'Invite tracker configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Vouch System
@app.route('/api/vouch-config', methods=['GET'])
def api_vouch_config():
    """Get vouch system configuration."""
    config = fetch_config_from_firebase()
    vc = config.get('vouch_config', {})
    return jsonify(vc)


@app.route('/api/vouch-config', methods=['POST'])
def api_vouch_config_save():
    """Save vouch system configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No vouch config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_vc = existing_config.get('vouch_config', {})

        if 'enabled' in new_config:
            existing_vc['enabled'] = new_config['enabled']
        if 'rating_channel' in new_config:
            existing_vc['rating_channel'] = new_config['rating_channel']
        if 'leaderboard_channel' in new_config:
            existing_vc['leaderboard_channel'] = new_config['leaderboard_channel']
        if 'min_rating' in new_config:
            existing_vc['min_rating'] = new_config['min_rating']
        if 'max_rating' in new_config:
            existing_vc['max_rating'] = new_config['max_rating']

        existing_vc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'vouch_config': existing_vc})

        return jsonify({
            'status': 'success',
            'message': 'Vouch configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Auto-Chat
@app.route('/api/auto-chat-config', methods=['GET'])
def api_auto_chat_config():
    """Get auto-chat configuration."""
    config = fetch_config_from_firebase()
    acc = config.get('auto_chat_config', {})
    return jsonify(acc)


@app.route('/api/auto-chat-config', methods=['POST'])
def api_auto_chat_config_save():
    """Save auto-chat configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No auto-chat config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_acc = existing_config.get('auto_chat_config', {})

        if 'enabled' in new_config:
            existing_acc['enabled'] = new_config['enabled']
        if 'channel_id' in new_config:
            existing_acc['channel_id'] = new_config['channel_id']
        if 'messages' in new_config:
            existing_acc['messages'] = new_config['messages']
        if 'interval_minutes' in new_config:
            existing_acc['interval_minutes'] = new_config['interval_minutes']

        existing_acc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'auto_chat_config': existing_acc})

        return jsonify({
            'status': 'success',
            'message': 'Auto-chat configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Server Info
@app.route('/api/serverinfo-config', methods=['GET'])
def api_serverinfo_config():
    """Get server info configuration."""
    config = fetch_config_from_firebase()
    sc = config.get('serverinfo_config', {})
    return jsonify(sc)


@app.route('/api/serverinfo-config', methods=['POST'])
def api_serverinfo_config_save():
    """Save server info configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No serverinfo config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_sc = existing_config.get('serverinfo_config', {})

        if 'show_boost' in new_config:
            existing_sc['show_boost'] = new_config['show_boost']
        if 'show_verification' in new_config:
            existing_sc['show_verification'] = new_config['show_verification']
        if 'show_region' in new_config:
            existing_sc['show_region'] = new_config['show_region']

        existing_sc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'serverinfo_config': existing_sc})

        return jsonify({
            'status': 'success',
            'message': 'Server info configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Utilities
@app.route('/api/utils-config', methods=['GET'])
def api_utils_config():
    """Get utilities configuration."""
    config = fetch_config_from_firebase()
    uc = config.get('utils_config', {})
    return jsonify(uc)


@app.route('/api/utils-config', methods=['POST'])
def api_utils_config_save():
    """Save utilities configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No utils config data'}), 400

        existing = db.collection(config_collection).document('settings').get()
        existing_config = existing.to_dict() if existing.exists else {}
        existing_uc = existing_config.get('utils_config', {})

        if 'eightball_responses' in new_config:
            existing_uc['eightball_responses'] = new_config['eightball_responses']

        existing_uc['updated_at'] = datetime.utcnow().isoformat()
        db.collection(config_collection).document('settings').update({'utils_config': existing_uc})

        return jsonify({
            'status': 'success',
            'message': 'Utilities configuration updated!'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # Initialize Firebase (continue even if it fails)
    firebase_ok = init_firebase()
    if firebase_ok:
        print("Firebase initialized for Web Panel")
    else:
        print("Firebase not initialized - Web Panel will use limited mode")

    # Run web panel on port 5000
    print("Starting New Bot Web Panel...")
    print("Open your browser to: http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)