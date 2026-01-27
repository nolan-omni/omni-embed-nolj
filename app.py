"""
Omni Embed Application - Simple Flask app for embedding Omni dashboards
Easily deployable to any Python hosting service (Render, Heroku, PythonAnywhere, etc.)
"""

import os
import json
import logging
import requests
import urllib.parse
import secrets
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
# Generate a secret key for sessions (in production, use a fixed secret from env)
app.secret_key = os.getenv('SECRET_KEY', secrets.token_hex(16))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Omni configuration
OMNI_ORG = os.getenv('OMNI_ORG', 'nolj')
OMNI_EMBED_SECRET = os.getenv('OMNI_EMBED_SECRET')
OMNI_API_URL = f"https://{OMNI_ORG}.omniapp.co/embed/sso/generate-url"
OMNI_BASE_URL = f"https://{OMNI_ORG}.embed-omniapp.co"
DEFAULT_DASHBOARD_ID = '4cea55ad'

# Feature flags
ENABLE_INVENTORY_FILTERS = os.getenv('ENABLE_INVENTORY_FILTERS', 'true').lower() == 'true'

# User profiles for quick login
USER_PROFILES = {
    'nolj': {
        'user_id': 'nolj',
        'name': 'Nolan',
        'password': 'omni',
        'entity': 'Washburne',
        'connection_id': '8d9266b9-5233-47c6-ae3b-76d86cf6ad07',
        'connection_role': 'RESTRICTED_QUERIER',
        'entity_folder_content_role': 'EDITOR',
        'groups': ['Embed User']
    },
    # DC 9 - Charleston SC profiles
    'DC 9 - Charleston SC': {
        'user_id': 'dc9-user',
        'name': 'DC 9 User',
        'password': 'omni',
        'entity': 'DC 9 - Charleston SC',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'VIEWER',
        'entity_folder_content_role': 'VIEWER',
        'userAttributes': {'dc_id': 9},
        'groups': ['Embed User']
    },
    'DC 9 - Charleston SC (Admin)': {
        'user_id': 'dc9-admin',
        'name': 'DC 9 Admin',
        'password': 'omni',
        'entity': 'DC 9 - Charleston SC',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'RESTRICTED_QUERIER',
        'entity_folder_content_role': 'MANAGER',
        'userAttributes': {'dc_id': 9},
        'groups': ['Embed User']
    },
    'DC 9 - Charleston SC (Ops)': {
        'user_id': 'dc9-ops',
        'name': 'DC 9 Ops',
        'password': 'omni',
        'entity': 'DC 9 - Charleston SC',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'RESTRICTED_QUERIER',
        'entity_folder_content_role': 'VIEWER',
        'userAttributes': {'dc_id': 9},
        'groups': ['Embed User']
    },
    # DC 4 - Los Angeles CA profiles
    'DC 4 - Los Angeles CA': {
        'user_id': 'dc4-user',
        'name': 'DC 4 User',
        'password': 'omni',
        'entity': 'DC 4 - Los Angeles CA',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'VIEWER',
        'entity_folder_content_role': 'VIEWER',
        'userAttributes': {'dc_id': 4},
        'groups': ['Embed User']
    },
    'DC 4 - Los Angeles CA (Admin)': {
        'user_id': 'dc4-admin',
        'name': 'DC 4 Admin',
        'password': 'omni',
        'entity': 'DC 4 - Los Angeles CA',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'RESTRICTED_QUERIER',
        'entity_folder_content_role': 'MANAGER',
        'userAttributes': {'dc_id': 4},
        'groups': ['Embed User']
    },
    'DC 4 - Los Angeles CA (Ops)': {
        'user_id': 'dc4-ops',
        'name': 'DC 4 Ops',
        'password': 'omni',
        'entity': 'DC 4 - Los Angeles CA',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'RESTRICTED_QUERIER',
        'entity_folder_content_role': 'VIEWER',
        'userAttributes': {'dc_id': 4},
        'groups': ['Embed User']
    },
    # DC 3 - Houston TX profiles
    'DC 3 - Houston TX': {
        'user_id': 'dc3-user',
        'name': 'DC 3 User',
        'password': 'omni',
        'entity': 'DC 3 - Houston TX',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'VIEWER',
        'entity_folder_content_role': 'VIEWER',
        'userAttributes': {'dc_id': 3},
        'groups': ['Embed User']
    },
    'DC 3 - Houston TX (Admin)': {
        'user_id': 'dc3-admin',
        'name': 'DC 3 Admin',
        'password': 'omni',
        'entity': 'DC 3 - Houston TX',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'RESTRICTED_QUERIER_NO_AI',
        'entity_folder_content_role': 'MANAGER',
        'userAttributes': {'dc_id': 3},
        'groups': ['Embed User'],
        'modelRoles': {'54b6b933-a900-4a2a-b731-f020459cb86e': 'RESTRICTED_QUERIER_NO_AI'}
    },
    'DC 3 - Houston TX (Ops)': {
        'user_id': 'dc3-ops',
        'name': 'DC 3 Ops',
        'password': 'omni',
        'entity': 'DC 3 - Houston TX',
        'connection_id': '98411dc2-a15c-459a-aebe-019ef30c38a4',
        'connection_role': 'RESTRICTED_QUERIER_NO_AI',
        'entity_folder_content_role': 'VIEWER',
        'userAttributes': {'dc_id': 3},
        'groups': ['Embed User']
    }
}

if not OMNI_EMBED_SECRET:
    print("⚠️  WARNING: OMNI_EMBED_SECRET not set!")
    print("   Get your secret key from: Settings → Embed → Admin in your Omni instance")


# Connection IDs for different dashboards/features
ELECTRICAL_CONNECTION_ID = '8d9266b9-5233-47c6-ae3b-76d86cf6ad07'
INVENTORY_CONNECTION_ID = '98411dc2-a15c-459a-aebe-019ef30c38a4'


def get_tab_visibility(connection_roles):
    """
    Determine which tabs should be visible based on user's connection roles.
    
    Returns a dict with boolean flags for each tab.
    
    Tab visibility rules:
    - Electrical Usage: requires electrical connection ID
    - Inventory: requires inventory connection ID
    - Application: requires inventory connection OR RESTRICTED_QUERIER role on any connection
    - AI Chat: requires RESTRICTED_QUERIER role on any connection
    
    Args:
        connection_roles: dict mapping connection_id -> role (e.g., {'conn_id': 'VIEWER'})
    
    Returns:
        dict with keys: show_electrical_tab, show_inventory_tab, 
                       show_application_tab, show_ai_chat_tab
    """
    if not isinstance(connection_roles, dict):
        connection_roles = {}
    
    # Check for specific connection access
    has_electrical_connection = ELECTRICAL_CONNECTION_ID in connection_roles
    has_inventory_connection = INVENTORY_CONNECTION_ID in connection_roles
    
    # Check for RESTRICTED_QUERIER role on any connection (for Application and AI Chat tabs)
    has_restricted_querier = any(
        role == 'RESTRICTED_QUERIER' 
        for role in connection_roles.values()
    )
    
    # Check for RESTRICTED_QUERIER or RESTRICTED_QUERIER_NO_AI (for Application tab only)
    has_restricted_querier_or_no_ai = any(
        role in ('RESTRICTED_QUERIER', 'RESTRICTED_QUERIER_NO_AI')
        for role in connection_roles.values()
    )
    
    return {
        'show_electrical_tab': has_electrical_connection,
        'show_inventory_tab': has_inventory_connection,
        'show_application_tab': has_inventory_connection or has_restricted_querier_or_no_ai,
        'show_ai_chat_tab': has_restricted_querier  # Only RESTRICTED_QUERIER, not RESTRICTED_QUERIER_NO_AI
    }


def generate_signed_url(content_path, external_id, name, options=None):
    """
    Generate a signed Omni embed URL using the Omni API endpoint.
    This uses the official API instead of manual signature generation.
    
    Args:
        content_path: Path to the content (e.g., /dashboards/4cea55ad) or None for APPLICATION mode
        external_id: Unique identifier for the user in your system
        name: Display name for the user
        options: Optional dict with theme, userAttributes, etc.
    
    Returns:
        Signed embed URL
    """
    if options is None:
        options = {}
    
    if not OMNI_EMBED_SECRET:
        raise ValueError("OMNI_EMBED_SECRET not configured")
    
    # Build request payload for Omni API
    # According to docs: https://docs.omni.co/embed/setup/standard-sso#api
    payload = {
        'externalId': external_id,
        'name': name,
        'secret': OMNI_EMBED_SECRET
    }
    
    # Always include contentPath (required by API)
    # For APPLICATION mode, this will be "/"
    if content_path:
        payload['contentPath'] = content_path
    
    # Add optional parameters
    # Note: JSON encoded values (userAttributes, connectionRoles, groups) should be URL encoded
    for key, value in options.items():
        if value is not None:
            if isinstance(value, dict):
                # JSON encode dictionaries and URL encode them
                json_value = json.dumps(value, separators=(',', ':'), sort_keys=True)
                payload[key] = urllib.parse.quote(json_value)
            elif isinstance(value, list):
                # JSON encode lists (e.g., groups) and URL encode them
                json_value = json.dumps(value, separators=(',', ':'))
                payload[key] = urllib.parse.quote(json_value)
            elif isinstance(value, bool):
                # Convert boolean to lowercase string
                payload[key] = str(value).lower()
            else:
                payload[key] = value
    
    # Log the request payload (without the secret)
    log_payload = {k: v for k, v in payload.items() if k != 'secret'}
    logger.info("Requesting signed URL from Omni API:")
    logger.info(f"  Endpoint: {OMNI_API_URL}")
    logger.info(f"  Payload (secret hidden): {json.dumps(log_payload, indent=2)}")
    
    try:
        # Make POST request to Omni API
        response = requests.post(
            OMNI_API_URL,
            json=payload,
            headers={'Content-Type': 'application/json'},
            timeout=10
        )
        
        # Check for HTTP errors
        response.raise_for_status()
        
        # Parse response - could be JSON with 'url' field or just the URL string
        try:
            result = response.json()
            if isinstance(result, dict) and 'url' in result:
                embed_url = result['url']
            elif isinstance(result, str):
                embed_url = result
            else:
                logger.error(f"Unexpected API response format: {result}")
                raise ValueError(f"API did not return a URL. Response: {result}")
        except (ValueError, json.JSONDecodeError):
            # Response might be plain text URL
            embed_url = response.text.strip()
            if not embed_url.startswith('http'):
                raise ValueError(f"API did not return a valid URL. Response: {embed_url}")
        
        logger.info("Successfully generated embed URL from API:")
        logger.info(embed_url)
        logger.info("=" * 80)
        return embed_url
    
    except requests.exceptions.RequestException as e:
        logger.error(f"Error calling Omni API: {e}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Response status: {e.response.status_code}")
            logger.error(f"Response body: {e.response.text}")
        raise ValueError(f"Failed to generate embed URL via API: {str(e)}")


@app.route('/')
def index():
    """Redirect to login or dashboard based on auth status"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'GET':
        # Pass profiles to template
        return render_template('login.html', profiles=USER_PROFILES)
    
    if request.method == 'POST':
        user_id = request.form.get('user_id', '').strip()
        name = request.form.get('name', '').strip()
        password = request.form.get('password', '').strip()
        
        # Validate password (hardcoded to "omni" for now)
        if password != 'omni':
            return render_template('login.html', error='Invalid password')
        
        # Validate required fields
        if not user_id or not name:
            return render_template('login.html', error='User ID and Name are required')
        
        # Store user info in session
        session['user_id'] = user_id
        session['name'] = name
        
        # Store optional Omni embed parameters
        # Basic parameters
        if request.form.get('email'):
            session['email'] = request.form.get('email', '').strip()
        if request.form.get('entity'):
            session['entity'] = request.form.get('entity', '').strip()
        if request.form.get('theme'):
            session['theme'] = request.form.get('theme', '').strip()
        if request.form.get('prefersDark'):
            session['prefersDark'] = request.form.get('prefersDark') == 'true'
        
        # userAttributes - parse as JSON
        user_attrs_str = request.form.get('userAttributes', '').strip()
        if user_attrs_str:
            try:
                user_attrs = json.loads(user_attrs_str)
                session['userAttributes'] = user_attrs
            except json.JSONDecodeError:
                return render_template('login.html', error='Invalid JSON in userAttributes field')
        
        # connectionRoles - build from connectionId and connectionRole dropdowns
        # Only set if both ID and role are provided; exclude parameter if role is not selected
        connection_id = request.form.get('connectionId', '').strip()
        connection_role = request.form.get('connectionRole', '').strip()
        logger.info(f"Login form - connectionId: '{connection_id}', connectionRole: '{connection_role}'")
        if connection_id and connection_role:
            # Build connectionRoles as JSON object
            session['connectionRoles'] = {connection_id: connection_role}
            logger.info(f"Set connectionRoles in session: {session['connectionRoles']}")
        else:
            # Exclude connectionRoles parameter if role is not selected (even if ID is populated)
            if 'connectionRoles' in session:
                logger.info("Clearing connectionRoles from session (ID or role missing)")
            session.pop('connectionRoles', None)
        
        # modelRoles - build from modelId and modelRole dropdowns
        # Only set if both ID and role are provided; exclude parameter if role is not selected
        model_id = request.form.get('modelId', '').strip()
        model_role = request.form.get('modelRole', '').strip()
        if model_id and model_role:
            # Build modelRoles as JSON object
            session['modelRoles'] = {model_id: model_role}
        else:
            # Exclude modelRoles parameter if role is not selected (even if ID is populated)
            session.pop('modelRoles', None)
        
        # entityFolderContentRole
        if request.form.get('entityFolderContentRole'):
            session['entityFolderContentRole'] = request.form.get('entityFolderContentRole', '').strip()
        
        # groups - comma-separated or JSON array
        groups_str = request.form.get('groups', '').strip()
        if groups_str:
            try:
                # Try parsing as JSON first
                groups = json.loads(groups_str)
                session['groups'] = groups if isinstance(groups, list) else [groups]
            except json.JSONDecodeError:
                # If not JSON, treat as comma-separated
                session['groups'] = [g.strip() for g in groups_str.split(',') if g.strip()]
        
        # Redirect to dashboard
        return redirect(url_for('dashboard'))
    
    # GET request - show login page
    return render_template('login.html')


@app.route('/logout')
def logout():
    """Logout and clear session"""
    session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard')
def dashboard():
    """Dashboard page with tabs"""
    # Check if user is logged in
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Get connection roles from session
    connection_roles = session.get('connectionRoles', {})
    logger.info(f"Dashboard - connection_roles from session: {connection_roles}")
    
    # Determine tab visibility based on connection roles
    tab_visibility = get_tab_visibility(connection_roles)
    logger.info(f"Dashboard - tab_visibility: {tab_visibility}")
    
    return render_template('dashboard.html',
                         org=OMNI_ORG,
                         dashboard_id=DEFAULT_DASHBOARD_ID,
                         user_id=session.get('user_id'),
                         user_name=session.get('name'),
                         last_embed_url=session.get('last_embed_url', ''),
                         enable_inventory_filters=ENABLE_INVENTORY_FILTERS,
                         **tab_visibility)


@app.route('/api/embed-url', methods=['POST'])
def get_embed_url():
    """API endpoint to generate signed embed URL"""
    # Check if user is logged in
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json() or {}
        
        # Use session data if not provided in request
        external_id = data.get('externalId', session.get('user_id'))
        name = data.get('name', session.get('name'))
        
        # Check if this is APPLICATION mode (full app, no specific content)
        mode = data.get('mode', '')
        content_path = data.get('contentPath')
        
        # For APPLICATION mode, use provided contentPath or default to "/root" (Hub page)
        # For other modes, use provided contentPath or default dashboard
        if mode == 'APPLICATION':
            # For APPLICATION mode, use provided contentPath or default to "/root" (Hub page)
            if not content_path:
                content_path = "/root"
        elif not content_path:
            dashboard_id = data.get('dashboardId', DEFAULT_DASHBOARD_ID)
            content_path = f"/dashboards/{dashboard_id}"
        
        # Validate required parameters
        if not external_id or not name:
            return jsonify({
                'error': 'Missing required parameters: externalId and name are required'
            }), 400
        
        # Build options dict from request data or session
        options = {}
        
        # Get parameters from request data first, then fall back to session
        param_keys = ['theme', 'userAttributes', 'connectionRoles', 'prefersDark', 
                     'customTheme', 'filterSearchParam', 'linkAccess', 'preserveEntityFolderContentRole',
                     'email', 'entity', 'groups', 'mode', 'entityFolderContentRole',
                     'entityFolderGroupContentRole', 'modelRoles', 'accessBoost', 'uiSettings']
        
        for key in param_keys:
            if key in data:
                options[key] = data[key]
            elif key in session:
                options[key] = session[key]
        
        if not OMNI_EMBED_SECRET:
            return jsonify({
                'error': 'OMNI_EMBED_SECRET not configured'
            }), 500
        
        embed_url = generate_signed_url(content_path, external_id, name, options)
        
        logger.info(f"Generated embed URL for user: {external_id} ({name})")
        logger.info(f"Content path: {content_path}")
        
        # Store the generated URL in session for display on dashboard
        session['last_embed_url'] = embed_url
        
        return jsonify({
            'embedUrl': embed_url,
            'contentPath': content_path,
            'externalId': external_id,
            'name': name
        })
    
    except Exception as e:
        return jsonify({
            'error': 'Failed to generate embed URL',
            'message': str(e)
        }), 500


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'org': OMNI_ORG,
        'secret_configured': bool(OMNI_EMBED_SECRET)
    })


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    print(f"🚀 Omni Embed App starting on http://localhost:{port}")
    print(f"📊 Dashboard: https://{OMNI_ORG}.omniapp.co/dashboards/{DEFAULT_DASHBOARD_ID}")
    print(f"🔑 Org: {OMNI_ORG}")
    
    if not OMNI_EMBED_SECRET:
        print("⚠️  WARNING: Set OMNI_EMBED_SECRET environment variable!")
    
    app.run(host='0.0.0.0', port=port, debug=debug)
