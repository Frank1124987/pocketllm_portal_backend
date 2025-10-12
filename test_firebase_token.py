#!/usr/bin/env python3
"""
Quick Firebase Token Verification Test
Run this locally to verify your token works
"""

import sys
import json
import firebase_admin
from firebase_admin import credentials, auth

def test_token():
    if len(sys.argv) < 2:
        print("Usage: python test_firebase_token.py <your-firebase-token>")
        print("\nTo get your token:")
        print("1. Open your frontend in browser")
        print("2. Sign in with Google")
        print("3. Open DevTools Console (F12)")
        print("4. Run: firebase.auth().currentUser.getIdToken().then(console.log)")
        print("5. Copy the token and paste as argument to this script")
        sys.exit(1)
    
    token = sys.argv[1]
    
    print("=" * 60)
    print("Firebase Token Verification Test")
    print("=" * 60)
    
    # Initialize Firebase
    try:
        cred_path = input("Enter path to service account JSON (or press Enter for default): ").strip()
        if not cred_path:
            cred_path = "pocketllm-portal-firebase-adminsdk-fbsvc-9c68739fde.json"
        
        print(f"\n1. Loading credentials from: {cred_path}")
        cred = credentials.Certificate(cred_path)
        
        print("2. Initializing Firebase Admin SDK...")
        firebase_admin.initialize_app(cred)
        print("   ✓ Firebase initialized\n")
        
    except Exception as e:
        print(f"   ✗ Failed to initialize: {e}")
        sys.exit(1)
    
    # Verify token
    try:
        print(f"3. Token info:")
        print(f"   Length: {len(token)}")
        print(f"   Preview: {token[:30]}...{token[-10:]}")
        
        print("\n4. Verifying token...")
        decoded = auth.verify_id_token(token)
        
        print("   ✓ TOKEN IS VALID!\n")
        print("5. User information:")
        print(f"   UID: {decoded['uid']}")
        print(f"   Email: {decoded.get('email', 'N/A')}")
        print(f"   Email Verified: {decoded.get('email_verified', False)}")
        print(f"   Name: {decoded.get('name', 'N/A')}")
        print(f"   Issuer: {decoded.get('iss', 'N/A')}")
        print(f"   Audience: {decoded.get('aud', 'N/A')}")
        
        print("\n" + "=" * 60)
        print("SUCCESS! Your token is valid.")
        print("If login fails on Cloud Run, the issue is likely:")
        print("  1. Firebase credentials not configured in Cloud Run")
        print("  2. Wrong service account file")
        print("  3. Clock skew on Cloud Run instance")
        print("=" * 60)
        
    except auth.InvalidIdTokenError as e:
        print(f"   ✗ INVALID TOKEN: {e}")
        print("\nPossible causes:")
        print("  - Token format is incorrect")
        print("  - Token is from a different Firebase project")
        print("  - Service account is for wrong project")
        
    except auth.ExpiredIdTokenError as e:
        print(f"   ✗ EXPIRED TOKEN: {e}")
        print("\nToken has expired. Get a fresh token and try again.")
        
    except Exception as e:
        print(f"   ✗ ERROR: {type(e).__name__}: {e}")

if __name__ == "__main__":
    test_token()
