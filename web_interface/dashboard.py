"""
Web Dashboard for Trading Vault Bot
Provides web interface for bot management
"""
from flask import Blueprint, render_template, request, jsonify
import os
import asyncio
from datetime import datetime, timezone

dashboard_app = Blueprint('dashboard', __name__)

# Import bot modules
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from firebase_client import (
    get_giveaways, set_giveaway, delete_giveaway,
    get_vouches, set_vouch,
    get_banner_config, set_banner_config,
    get_welcome_config, set_welcome_config,
    get_store_config, set_store_config,
    get_document, set_document
)

from config import (
    SUPPORT_ROLE_ID, CATEGORY_ID, LOG_CHANNEL_ID,
    RATING_CHANNEL_ID, VOUCH_CHANNEL_ID,
    SYNC_GUILD_ID, get_data_dir
)


# Helper functions for async operations
def run_async(coro):
    """Run async function in sync context"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# Routes
@dashboard_app.route('/')
def index():
    """Dashboard home"""
    return render_template('index.html')


@dashboard_app.route('/status')
def status():
    """Bot status page"""
    return render_template('status.html')


@dashboard_app.route('/config')
def config():
    """Configuration page"""
    return render_template('config.html')


@dashboard_app.route('/giveaways')
def giveaways():
    """Giveaways management page"""
    return render_template('giveaways.html')


@dashboard_app.route('/tickets')
def tickets():
    """Tickets overview page"""
    return render_template('tickets.html')


@dashboard_app.route('/vouches')
def vouches():
    """Vouches management page"""
    return render_template('vouches.html')


@dashboard_app.route('/invites')
def invites():
    """Invite tracker page"""
    return render_template('invites.html')


# API Routes
@dashboard_app.route('/api/status')
def api_status():
    """Get bot status"""
    try:
        # Get Firebase connection status
        from firebase_client import get_db
        db = get_db()
        firebase_status = "connected" if db else "disconnected"
        
        # Get giveaway count
        giveaways = run_async(get_giveaways())
        giveaway_count = len(giveaways)
        
        # Get vouch count
        vouches = run_async(get_vouches())
        vouch_count = len([v for v in vouches.values() if v.get('user_id')])
        
        return jsonify({
            "status": "running",
            "firebase": firebase_status,
            "giveaways": giveaway_count,
            "vouches": vouch_count,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@dashboard_app.route('/api/config/banner', methods=['GET', 'POST'])
def api_banner_config():
    """Get or update banner configuration"""
    if request.method == 'GET':
        config = run_async(get_banner_config())
        return jsonify(config)
    else:
        try:
            data = request.json
            success = run_async(set_banner_config(data))
            if success:
                return jsonify({"status": "success"})
            return jsonify({"status": "error"}), 500
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500


@dashboard_app.route('/api/config/welcome', methods=['GET', 'POST'])
def api_welcome_config():
    """Get or update welcome configuration"""
    if request.method == 'GET':
        config = run_async(get_welcome_config())
        return jsonify(config)
    else:
        try:
            data = request.json
            success = run_async(set_welcome_config(data))
            if success:
                return jsonify({"status": "success"})
            return jsonify({"status": "error"}), 500
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500


@dashboard_app.route('/api/giveaways', methods=['GET', 'POST'])
def api_giveaways():
    """Get or create giveaways"""
    if request.method == 'GET':
        giveaways = run_async(get_giveaways())
        return jsonify(giveaways)
    else:
        try:
            data = request.json
            giveaway_id = data.get('id') or str(int(datetime.now().timestamp()))
            
            # Ensure required fields are set
            if 'ended' not in data:
                data['ended'] = False
            if 'participants' not in data:
                data['participants'] = []
            if 'winners_count' not in data:
                data['winners_count'] = data.get('winners', 1)
            
            # If channel_id is provided, mark for pending post
            channel_id = data.get('channel_id')
            if channel_id:
                data['pending_post'] = True
                data['channel_id'] = int(channel_id)
            
            success = run_async(set_giveaway(giveaway_id, data))
            if success:
                if channel_id:
                    return jsonify({"status": "success", "id": giveaway_id, "message": "Giveaway will be posted to the specified channel by the bot"})
                return jsonify({"status": "success", "id": giveaway_id})
            return jsonify({"status": "error"}), 500
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500


@dashboard_app.route('/api/giveaways/<giveaway_id>', methods=['DELETE'])
def api_delete_giveaway(giveaway_id):
    """Delete a giveaway"""
    try:
        from firebase_client import delete_giveaway
        success = run_async(delete_giveaway(giveaway_id))
        if success:
            return jsonify({"status": "success"})
        return jsonify({"status": "error"}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@dashboard_app.route('/api/vouches', methods=['GET'])
def api_vouches():
    """Get all vouches"""
    try:
        vouches = run_async(get_vouches())
        # Filter to only show vouch entries (not user entries)
        vouch_list = []
        for code, data in vouches.items():
            if data.get('user_id'):
                vouch_list.append({
                    'code': code,
                    'user_id': data.get('user_id'),
                    'staff_id': data.get('staff_id'),
                    'item': data.get('item'),
                    'price': data.get('display_price'),
                    'generated_at': data.get('generated_at'),
                    'used': data.get('used', False)
                })
        return jsonify(vouch_list)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@dashboard_app.route('/api/invites', methods=['GET'])
def api_invites():
    """Get invite data"""
    try:
        from firebase_client import get_invites
        invites = run_async(get_invites())
        return jsonify(invites)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
