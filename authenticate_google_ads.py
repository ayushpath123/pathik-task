#!/usr/bin/env python3
"""
Google Ads API Authentication Script
This script will help you get the refresh token for Google Ads API
"""

import urllib.parse
import webbrowser
import http.server
import socketserver
from urllib.parse import urlparse, parse_qs
import requests
import json
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), 'backend', '.env'))

# Get OAuth credentials from environment variables
CLIENT_ID = os.getenv('GOOGLE_ADS_CLIENT_ID')
CLIENT_SECRET = os.getenv('GOOGLE_ADS_CLIENT_SECRET')
REDIRECT_URI = "http://localhost:8080"
SCOPE = "https://www.googleapis.com/auth/adwords"

# Global variable to store the authorization code
auth_code = None

class OAuthHandler(http.server.SimpleHTTPRequestHandler):
    """Handler for OAuth callback"""
    
    def do_GET(self):
        global auth_code
        query_params = parse_qs(urlparse(self.path).query)
        
        if 'code' in query_params:
            auth_code = query_params['code'][0]
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b"""
            <html>
            <head><title>Authorization Successful</title></head>
            <body>
                <h1>Authorization Successful!</h1>
                <p>You can close this window and return to the terminal.</p>
                <p>The authorization code has been captured.</p>
            </body>
            </html>
            """)
        else:
            self.send_response(400)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(b"<html><body><h1>Error: No authorization code received</h1></body></html>")
    
    def log_message(self, format, *args):
        """Suppress server logs"""
        pass

def get_authorization_code():
    """Step 1: Get authorization code from user"""
    print("=" * 70)
    print("Google Ads API - Authentication Script")
    print("=" * 70)
    print()
    print("Step 1: Opening browser for authorization...")
    print()
    
    # Build authorization URL
    auth_params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPE,
        "response_type": "code",
        "access_type": "offline",
        "prompt": "consent"  # Force consent screen to get refresh token
    }
    
    auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(auth_params)
    
    print(f"Authorization URL: {auth_url}")
    print()
    print("A browser window will open. Please:")
    print("1. Sign in with your Google account (ayushpathak308@gmail.com)")
    print("2. If you see 'unverified app' warning:")
    print("   - Click 'Advanced'")
    print("   - Click 'Go to [Your App Name] (unsafe)'")
    print("3. Click 'Allow' to grant permissions")
    print()
    print("Waiting for authorization...")
    print()
    
    # Start local server to receive callback
    PORT = 8080
    with socketserver.TCPServer(("", PORT), OAuthHandler) as httpd:
        # Open browser
        webbrowser.open(auth_url)
        
        # Wait for callback (timeout after 5 minutes)
        httpd.timeout = 300
        httpd.handle_request()
    
    return auth_code

def exchange_code_for_tokens(auth_code):
    """Step 2: Exchange authorization code for tokens"""
    print("=" * 70)
    print("Step 2: Exchanging authorization code for tokens...")
    print("=" * 70)
    print()
    
    token_url = "https://oauth2.googleapis.com/token"
    token_data = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "code": auth_code,
        "grant_type": "authorization_code",
        "redirect_uri": REDIRECT_URI
    }
    
    try:
        response = requests.post(token_url, data=token_data)
        response.raise_for_status()
        tokens = response.json()
        
        return tokens
    except requests.exceptions.RequestException as e:
        print(f"Error exchanging code for tokens: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response: {e.response.text}")
        return None

def main():
    """Main function"""
    # Check if credentials are loaded
    if not CLIENT_ID or not CLIENT_SECRET:
        print("=" * 70)
        print("ERROR: Missing OAuth credentials!")
        print("=" * 70)
        print()
        print("Please make sure you have:")
        print("1. Created backend/.env file from env.template")
        print("2. Added GOOGLE_ADS_CLIENT_ID to backend/.env")
        print("3. Added GOOGLE_ADS_CLIENT_SECRET to backend/.env")
        print()
        print("Run: cd backend && cp env.template .env")
        print("Then edit .env with your credentials")
        return
    
    try:
        # Step 1: Get authorization code
        code = get_authorization_code()
        
        if not code:
            print("Error: No authorization code received")
            print()
            print("Alternative: You can manually copy the authorization code from the URL")
            print("and paste it here:")
            code = input("Paste authorization code: ").strip()
            
            if not code:
                print("No code provided. Exiting.")
                return
        
        # Step 2: Exchange for tokens
        tokens = exchange_code_for_tokens(code)
        
        if not tokens:
            print("Failed to get tokens. Please try again.")
            return
        
        # Display results
        print()
        print("=" * 70)
        print("SUCCESS! Your Tokens:")
        print("=" * 70)
        print()
        
        if 'refresh_token' in tokens:
            print("REFRESH TOKEN (Copy this!):")
            print("-" * 70)
            print(tokens['refresh_token'])
            print("-" * 70)
            print()
        else:
            print("⚠️  WARNING: No refresh token in response!")
            print("This might happen if you've already authorized this app before.")
            print("Try revoking access and trying again.")
            print()
        
        if 'access_token' in tokens:
            print("Access Token (temporary, expires soon):")
            print(tokens.get('access_token', 'N/A')[:50] + "...")
            print()
        
        print("=" * 70)
        print("Next Steps:")
        print("=" * 70)
        print("1. Copy the REFRESH TOKEN above")
        print("2. Paste it when asked")
        print("3. I'll add it to your .env file")
        print("=" * 70)
        
    except KeyboardInterrupt:
        print("\n\nCancelled by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    try:
        import requests
    except ImportError:
        print("Error: 'requests' library not found")
        print("Install it with: pip install requests")
        exit(1)
    
    main()

