"""
New Bot Simple Web Panel
A minimal Flask web panel that serves a basic configuration dashboard.
Runs in limited mode without Firebase key, full mode with key.
"""

import sys
import os
from flask import Flask, render_template_string, request, jsonify

# Ensure UTF-8 output
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# Add new_bot directory to Python path
sys.path.insert(0, os.path.dirname(__file__) + '/../')

app = Flask(__name__)

# Configuration defaults - inline to avoid import issues
DEFAULT_CONFIG = {
    'feature_toggles': {
        'tickets': True,
        'purchases': True,
        'giveaways': True,
        'welcomer': True,
        'invite_tracker': True,
        'vouch': True,
        'payments': True,
        'auto_chat': True,
        'serverinfo': True,
        'eightball': True,
        'poll': True,
        'suggest': True,
    },
    'ticket_config': {
        'ticket_category': 'ticket',
        'transcript_category': 'transcripts',
        'max_tickets_per_user': 5,
    },
    'payment_config': {
        'wallet_address': '',
        'usdc_address': '',
        'sol_address': '',
        'eth_address': '',
    },
    'store_config': {
        'store_enabled': False,
        'items': [],
    },
    'welcomer_config': {
        'welcome_message': 'Welcome to the server, {user}!',
        'goodbye_message': 'Goodbye, {user}!',
        'welcome_role': '',
    },
    'giveaway_config': {
        'giveaway_channel': '',
        'reroll_message': '',
    },
    'invite_config': {
        'leaderboard_channel': '',
        'top_role': '',
    },
    'vouch_config': {
        'vouch_channel': '',
        'leaderboard_enabled': True,
    },
    'utils_config': {
        'bot_prefix': '/',
    },
}

# Firebase state
FIREBASE_INITIALIZED = False
db = None
CONFIG_COLLECTION = 'new_bot_config'


def init_firebase():
    """Initialize Firebase connection if service account key exists."""
    global db, FIREBASE_INITIALIZED
    service_account_path = os.path.join(os.path.dirname(__file__), '..', 'new_bot_firebase_key.json')
    
    if os.path.exists(service_account_path):
        try:
            from firebase_admin import firestore, credentials
            cred = credentials.Certificate(service_account_path)
            import firebase_admin
            firebase_admin.initialize_app(cred)
            db = firestore.client()
            FIREBASE_INITIALIZED = True
            print("Firebase initialized for Web Panel")
            return True
        except Exception as e:
            print("Firebase init error: " + str(e))
            FIREBASE_INITIALIZED = False
            return False
    else:
        FIREBASE_INITIALIZED = False
        print("Firebase not initialized - Web Panel will use limited mode")
        return False


def fetch_config():
    """Fetch configuration from Firebase or return defaults."""
    if FIREBASE_INITIALIZED and db is not None:
        try:
            doc_ref = db.collection(CONFIG_COLLECTION).document('settings')
            doc = doc_ref.get()
            if doc.exists:
                return doc.to_dict()
            else:
                # Save defaults if document doesn't exist
                doc_ref.set(DEFAULT_CONFIG)
                return DEFAULT_CONFIG
        except Exception as e:
            print("Error fetching config from Firebase: " + str(e))
    
    # Return defaults (limited mode or document doesn't exist)
    return DEFAULT_CONFIG.copy()


# Simple HTML template inline
PANEL_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Trading Vault New Bot - Web Panel</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root { --bg: #0f0f23; --bg-secondary: #1a1a3a; --card: #16213e; --primary: #4f46e5; }
        * { box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: var(--bg); color: var(--muted); min-height: 100vh; margin: 0; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .card { background: var(--card); padding: 20px; margin: 20px 0; border-radius: 8px; }
        .btn { padding: 10px 20px; background: var(--primary); color: white; border: none; border-radius: 4px; cursor: pointer; }
        .btn-secondary { background: #64748b; color: white; }
        input, select { width: 100%; padding: 8px; margin: 5px 0; border: 1px solid #334155; border-radius: 4px; }
        .toggle { display: flex; align-items: center; gap: 10px; margin: 5px 0; }
        .status { width: 12px; height: 12px; border-radius: 50%; }
        .status.on { background: #10b981; }
        .status.off { background: #ef4444; }
        .navbar { display: flex; gap: 10px; margin-bottom: 20px; }
        .nav-link { padding: 10px 20px; background: var(--bg-secondary); color: var(--muted); border-radius: 4px; text-decoration: none; }
        .nav-link.active { background: var(--primary); color: white; }
        .mode-indicator { padding: 8px 16px; background: #1f2937; border-radius: 4px; display: inline-block; margin: 10px 0; }
    </style>
</head>
<body>
    <nav class="navbar">
        <a href="#" class="nav-link active" onclick="showTab('dashboard')">Dashboard</a>
        <a href="#" class="nav-link" onclick="showTab('ticket')">Ticket System</a>
        <a href="#" class="nav-link" onclick="showTab('payment')">Payment</a>
        <a href="#" class="nav-link" onclick="showTab('store')">Store</a>
        <a href="#" class="nav-link" onclick="showTab('community')">Community</a>
        <a href="#" class="nav-link" onclick="showTab('general')">General</a>
    </nav>
    
    <div class="container">
        <div class="mode-indicator" id="modeIndicator">
            Mode: {'Firebase' if FIREBASE_INITIALIZED else 'Limited'}
        </div>
        
        <div id="dashboard" class="tab-pane active">
            <h1>Dashboard</h1>
            <div class="card">
                <h3>Feature Toggles</h3>
                <div id="toggles"></div>
            </div>
        </div>
        
        <div id="ticket" class="tab-pane">
            <h1>Ticket System</h1>
            <div class="card">
                <p>Ticket category: {{ config.ticket_config.ticket_category }}</p>
                <p>Max tickets per user: {{ config.ticket_config.max_tickets_per_user }}</p>
            </div>
        </div>
        
        <div id="payment" class="tab-pane">
            <h1>Payment System</h1>
            <div class="card">
                <p>USDC Wallet: {{ config.payment_config.usdc_address | default('Not set') }}</p>
                <p>SOL Wallet: {{ config.payment_config.sol_address | default('Not set') }}</p>
                <p>ETH Wallet: {{ config.payment_config.eth_address | default('Not set') }}</p>
            </div>
        </div>
        
        <div id="store" class="tab-pane">
            <h1>Store System</h1>
            <div class="card">
                <p>Store enabled: {{ config.store_config.store_enabled }}</p>
            </div>
        </div>
        
        <div id="community" class="tab-pane">
            <h1>Community</h1>
            <div class="card">
                <p>Welcome message: {{ config.welcomer_config.welcome_message | default('Not set') }}</p>
            </div>
        </div>
        
        <div id="general" class="tab-pane">
            <h1>General Settings</h1>
            <div class="card">
                <p>Bot prefix: {{ config.utils_config.bot_prefix }}</p>
            </div>
        </div>
    </div>

    <script>
        function showTab(tabName) {
            document.querySelectorAll('.tab-pane').forEach(t => t.classList.remove('active'));
            document.getElementById(tabName).classList.add('active');
        }
        
        // Load config on page load
        fetch('/api/config')
            .then(res => res.json())
            .then(config => {
                renderToggles(config.feature_toggles || {});
                updateModeIndicator();
            })
            .catch(err => console.error('Failed to load config'));
        
        function renderToggles(toggles) {
            const container = document.getElementById('toggles');
            const keys = ['tickets', 'purchases', 'giveaways', 'welcomer', 'invite_tracker', 'vouch', 'payments', 'auto_chat', 'serverinfo', 'eightball', 'poll', 'suggest'];
            container.innerHTML = keys.map(key => {
                const checked = toggles[key] !== false;
                return '<div class="toggle"><input type="checkbox" id="toggle-' + key + '" ' + (checked ? 'checked' : '') + ' data-key="' + key + '"><span>' + key.replace('_', ' ') + '</span></div>';
            }).join('');
            
            // Add event listeners
            container.querySelectorAll('input').forEach(input => {
                input.addEventListener('change', () => {
                    fetch('/api/' + input.dataset.key + '-config', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ enabled: input.checked })
                    });
                });
            });
        }
        
        function updateModeIndicator() {
            const indicator = document.getElementById('modeIndicator');
            indicator.innerText = 'Mode: ' + (window.FIREBASE_INITIALIZED ? 'Firebase' : 'Limited');
        }
    </script>
</body>
</html>'''


@app.route('/')
def index():
    """Main web panel dashboard."""
    config = fetch_config()
    return render_template_string(PANEL_HTML, config=config, FIREBASE_INITIALIZED=FIREBASE_INITIALIZED)


@app.route('/api/config', methods=['GET'])
def api_config():
    """API endpoint to get current configuration."""
    try:
        config = fetch_config()
        return jsonify(config)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/config', methods=['POST'])
def api_config_save():
    """API endpoint to save configuration."""
    try:
        new_config = request.json
        if not new_config:
            return jsonify({'error': 'No configuration data provided'}), 400
        
        service_account_path = os.path.join(os.path.dirname(__file__), '..', 'new_bot_firebase_key.json')
        
        if os.path.exists(service_account_path) and FIREBASE_INITIALIZED:
            # Save to Firebase
            doc_ref = db.collection(CONFIG_COLLECTION).document('settings')
            doc_ref.set(new_config)
            return jsonify({'status': 'success', 'message': 'Configuration saved to Firebase!'})
        else:
            # In limited mode, we can't persist, just acknowledge
            return jsonify({'status': 'limited', 'message': 'Configuration acknowledged (limited mode - no Firebase)'})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/toggle/<system>', methods=['POST'])
def api_toggle(system):
    """API endpoint to toggle a feature on/off."""
    try:
        if not request.json or 'enabled' not in request.json:
            return jsonify({'error': 'Missing enabled field'}), 400
        
        enabled = request.json['enabled']
        
        if FIREBASE_INITIALIZED and db is not None:
            # Save to Firebase
            doc_ref = db.collection(CONFIG_COLLECTION).document('settings')
            doc = doc_ref.get()
            config = doc.to_dict() if doc.exists else DEFAULT_CONFIG.copy()
            
            if 'feature_toggles' not in config:
                config['feature_toggles'] = DEFAULT_CONFIG['feature_toggles']
            
            config['feature_toggles'][system] = enabled
            
            doc_ref.set(config)
            return jsonify({'status': 'success', 'system': system, 'enabled': enabled})
        else:
            # In limited mode, just acknowledge
            return jsonify({'status': 'limited', 'system': system, 'enabled': enabled})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    init_firebase()
    
    print("Starting New Bot Web Panel...")
    print("Open your browser to: http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)