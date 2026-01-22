"""
Omni Embed Application - Simple Flask app for embedding Omni dashboards
Easily deployable to any Python hosting service (Render, Heroku, PythonAnywhere, etc.)
"""

import os
import json
import logging
import requests
import urllib.parse
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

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

if not OMNI_EMBED_SECRET:
    print("⚠️  WARNING: OMNI_EMBED_SECRET not set!")
    print("   Get your secret key from: Settings → Embed → Admin in your Omni instance")


def generate_signed_url(content_path, external_id, name, options=None):
    """
    Generate a signed Omni embed URL using the Omni API endpoint.
    This uses the official API instead of manual signature generation.
    
    Args:
        content_path: Path to the content (e.g., /dashboards/4cea55ad)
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
        'contentPath': content_path,
        'externalId': external_id,
        'name': name,
        'secret': OMNI_EMBED_SECRET,
        'mode': 'SINGLE_CONTENT'  # Set mode to SINGLE_CONTENT as requested
    }
    
    # Add optional parameters
    # Note: JSON encoded values (userAttributes, connectionRoles) should be URL encoded
    for key, value in options.items():
        if value is not None:
            if isinstance(value, dict):
                # JSON encode dictionaries and URL encode them
                json_value = json.dumps(value, separators=(',', ':'), sort_keys=True)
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
    """Main page with embedded dashboard"""
    return render_template('index.html', 
                         org=OMNI_ORG, 
                         dashboard_id=DEFAULT_DASHBOARD_ID)


@app.route('/api/embed-url', methods=['POST'])
def get_embed_url():
    """API endpoint to generate signed embed URL"""
    try:
        data = request.get_json() or {}
        
        content_path = data.get('contentPath')
        external_id = data.get('externalId')
        name = data.get('name')
        
        # If contentPath not provided, use default dashboard
        if not content_path:
            dashboard_id = data.get('dashboardId', DEFAULT_DASHBOARD_ID)
            content_path = f"/dashboards/{dashboard_id}"
        
        # Validate required parameters
        if not external_id or not name:
            return jsonify({
                'error': 'Missing required parameters: externalId and name are required'
            }), 400
        
        # Build options dict
        options = {}
        for key in ['theme', 'userAttributes', 'connectionRoles', 'prefersDark', 
                   'customTheme', 'filterSearchParam', 'linkAccess', 'preserveEntityFolderContentRole']:
            if key in data:
                options[key] = data[key]
        
        if not OMNI_EMBED_SECRET:
            return jsonify({
                'error': 'OMNI_EMBED_SECRET not configured'
            }), 500
        
        embed_url = generate_signed_url(content_path, external_id, name, options)
        
        logger.info(f"Generated embed URL for user: {external_id} ({name})")
        logger.info(f"Content path: {content_path}")
        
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
