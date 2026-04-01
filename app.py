from flask import Flask, render_template, request, jsonify, redirect, url_for
import os
import json
from difflib import SequenceMatcher
from typing import Optional, Dict, List

import requests as http_requests
from dotenv import load_dotenv

load_dotenv()

from splitwise_client import SplitwiseClient
from nlp import parse_expense_intent

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-prod')


@app.after_request
def add_cors_headers(response):
    origin = request.headers.get('Origin', '')
    # Allow Chrome extensions and localhost frontends
    if origin.startswith('chrome-extension://') or origin.startswith('http://localhost'):
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response


@app.route('/api/add-expense', methods=['OPTIONS'])
def add_expense_preflight():
    return '', 204

CONFIG_FILE = os.path.join(os.path.dirname(__file__), 'config.json')
SPLITWISE_CLIENT_ID = os.getenv('SPLITWISE_CLIENT_ID', '')
SPLITWISE_CLIENT_SECRET = os.getenv('SPLITWISE_CLIENT_SECRET', '')
BASE_URL = os.getenv('BASE_URL', 'http://localhost:8000').rstrip('/')


# ---------------------------------------------------------------------------
# Config helpers
# ---------------------------------------------------------------------------

def load_config() -> Dict:
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}


def save_config(config: Dict):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)


def get_client() -> Optional[SplitwiseClient]:
    token = load_config().get('access_token')
    return SplitwiseClient(token) if token else None


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    config = load_config()
    return render_template(
        'index.html',
        is_authenticated=bool(config.get('access_token')),
        current_user=config.get('current_user'),
        default_group=config.get('default_group'),
        base_url=BASE_URL,
    )


# ---------------------------------------------------------------------------
# OAuth flow
# ---------------------------------------------------------------------------

@app.route('/oauth/start')
def oauth_start():
    if not SPLITWISE_CLIENT_ID:
        return "SPLITWISE_CLIENT_ID is not set. Add it to your .env file.", 500
    callback = f"{BASE_URL}/oauth/callback"
    auth_url = (
        f"https://secure.splitwise.com/oauth/authorize"
        f"?client_id={SPLITWISE_CLIENT_ID}"
        f"&redirect_uri={callback}"
        f"&response_type=code"
    )
    return redirect(auth_url)


@app.route('/oauth/callback')
def oauth_callback():
    code = request.args.get('code')
    if not code:
        return "OAuth error: no code returned from Splitwise.", 400

    callback = f"{BASE_URL}/oauth/callback"
    resp = http_requests.post(
        'https://secure.splitwise.com/oauth/token',
        data={
            'grant_type': 'authorization_code',
            'client_id': SPLITWISE_CLIENT_ID,
            'client_secret': SPLITWISE_CLIENT_SECRET,
            'redirect_uri': callback,
            'code': code,
        },
    )
    if resp.status_code != 200:
        return f"Token exchange failed: {resp.text}", 400

    token_data = resp.json()
    access_token = token_data.get('access_token')
    if not access_token:
        return f"Token exchange failed — Splitwise returned: {token_data}", 400

    try:
        client = SplitwiseClient(access_token)
        user = client.get_current_user()
    except Exception as exc:
        return f"Could not fetch Splitwise user: {exc}", 400

    config = load_config()
    config['access_token'] = access_token
    config['current_user'] = {
        'id': user['id'],
        'name': f"{user['first_name']} {user.get('last_name', '')}".strip(),
        'email': user.get('email', ''),
    }
    save_config(config)

    return render_template('callback.html', user=config['current_user'])


@app.route('/oauth/disconnect', methods=['POST'])
def oauth_disconnect():
    config = load_config()
    config.pop('access_token', None)
    config.pop('current_user', None)
    save_config(config)
    return redirect(url_for('index'))


# ---------------------------------------------------------------------------
# Setup APIs (used by the web UI)
# ---------------------------------------------------------------------------

@app.route('/api/groups')
def api_groups():
    client = get_client()
    if not client:
        return jsonify({'error': 'Not authenticated'}), 401
    return jsonify({'groups': client.get_groups()})


@app.route('/api/friends')
def api_friends():
    client = get_client()
    if not client:
        return jsonify({'error': 'Not authenticated'}), 401
    return jsonify({'friends': client.get_friends()})


@app.route('/api/set-default-group', methods=['POST'])
def api_set_default_group():
    data = request.json or {}
    config = load_config()
    config['default_group'] = {
        'id': data.get('id'),
        'name': data.get('name'),
    }
    save_config(config)
    return jsonify({'success': True})


# ---------------------------------------------------------------------------
# Main Siri Shortcut endpoint
# ---------------------------------------------------------------------------

@app.route('/api/add-expense', methods=['POST'])
def add_expense():
    """
    Called by the Siri Shortcut.
    Body: {"text": "I paid $60 for dinner with John and Sarah"}
    Returns: {"success": true, "message": "Added $60 for dinner. John owes you $20, Sarah owes you $20."}
    """
    data = request.json or {}
    text = data.get('text', '').strip()
    if not text:
        return jsonify({'success': False, 'message': 'No text provided.'}), 400

    client = get_client()
    if not client:
        return jsonify({
            'success': False,
            'message': 'SahaSplit is not connected to Splitwise. Open the setup page to connect.',
        }), 401

    config = load_config()
    current_user = config.get('current_user', {})
    default_group = config.get('default_group')

    # Fetch friends for name-resolution context
    try:
        friends = client.get_friends()
    except Exception:
        friends = []

    friend_names = [f['name'] for f in friends]

    # Parse intent with LLM
    intent = parse_expense_intent(text, friend_names, current_user.get('name', 'me'))
    if not intent or not intent.get('amount'):
        return jsonify({
            'success': False,
            'message': f"Couldn't understand \"{text}\". Try: \"I paid $30 for pizza with John\".",
        }), 400

    amount: float = intent['amount']
    description: str = intent.get('description') or 'Expense'
    payer_hint: str = (intent.get('payer') or 'me').lower().strip()
    split_with_names: List[str] = intent.get('split_with') or []
    split_equally: bool = intent.get('split_equally', True)

    # Resolve payer
    if not current_user.get('id'):
        return jsonify({
            'success': False,
            'message': 'SahaSplit is not connected to Splitwise. Open the setup page to connect.',
        }), 401

    if payer_hint in ('me', 'i', current_user.get('name', '').lower()):
        payer_id = current_user['id']
    else:
        matched_payer = _fuzzy_find(friends, payer_hint)
        if not matched_payer:
            return jsonify({
                'success': False,
                'message': f"Couldn't find \"{intent.get('payer')}\" in your Splitwise friends.",
            }), 400
        payer_id = matched_payer['id']

    # Resolve split_with names to friend records
    resolved_split: List[Dict] = []
    unresolved: List[str] = []
    for name in split_with_names:
        match = _fuzzy_find(friends, name)
        if match:
            resolved_split.append(match)
        else:
            unresolved.append(name)

    if unresolved:
        return jsonify({
            'success': False,
            'message': f"Couldn't find in your Splitwise friends: {', '.join(unresolved)}. Check the name or add them on Splitwise first.",
        }), 400

    # Deduplicate: payer should not also appear in split_with
    resolved_split = [f for f in resolved_split if f['id'] != payer_id]

    if not resolved_split:
        return jsonify({
            'success': False,
            'message': "Who should this be split with? Try: \"I paid $30 for lunch with Sarah\".",
        }), 400

    # Build per-user shares
    all_participant_ids = [payer_id] + [f['id'] for f in resolved_split]
    n = len(all_participant_ids)

    if split_equally:
        share = round(amount / n, 2)
        payer_owed = round(amount - share * (n - 1), 2)  # absorbs rounding
    else:
        # Payer fronted the full amount; each non-payer owes equal split
        share = round(amount / (n - 1), 2) if n > 1 else amount
        payer_owed = round(amount - share * (n - 1), 2)

    users_payload = [{'user_id': payer_id, 'paid_share': f'{amount:.2f}', 'owed_share': f'{payer_owed:.2f}'}]
    for friend in resolved_split:
        users_payload.append({
            'user_id': friend['id'],
            'paid_share': '0.00',
            'owed_share': f'{share:.2f}',
        })

    group_id = default_group.get('id') if default_group else None

    try:
        expense = client.create_expense(
            cost=f'{amount:.2f}',
            description=description,
            group_id=group_id,
            users=users_payload,
        )
    except Exception as exc:
        return jsonify({'success': False, 'message': f'Splitwise error: {exc}'}), 500

    if not expense:
        return jsonify({'success': False, 'message': 'Failed to create expense in Splitwise.'}), 500

    # Build readable confirmation
    if split_equally:
        owe_lines = [f"{f['name']} owes ${share:.2f}" for f in resolved_split]
    else:
        owe_lines = [f"{f['name']} owes ${share:.2f}" for f in resolved_split]

    message = f"Added ${amount:.2f} for {description}. {'. '.join(owe_lines)}."
    if group_id and default_group:
        message += f" (in {default_group['name']})"

    return jsonify({'success': True, 'message': message})


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fuzzy_find(friends: List[Dict], name: str) -> Optional[Dict]:
    """Return the best-matching friend for a given name string."""
    name_lower = name.lower().strip()
    best, best_ratio = None, 0.0

    for friend in friends:
        fname = friend['name'].lower()
        ratio = SequenceMatcher(None, name_lower, fname).ratio()
        # Boost score for containment
        if name_lower in fname or fname in name_lower:
            ratio = max(ratio, 0.8)
        if ratio > best_ratio:
            best_ratio = ratio
            best = friend

    return best if best_ratio >= 0.5 else None


if __name__ == '__main__':
    port = int(os.getenv('PORT', 8000))
    app.run(debug=True, host='0.0.0.0', port=port)
