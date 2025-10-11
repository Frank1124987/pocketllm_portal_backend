# Firebase Integration Setup Guide

## Overview

The backend now integrates with Firebase for:
- **Firebase Authentication** - User login/logout
- **Cloud Firestore** - Persistent chat history storage

## Prerequisites

1. Firebase project created at https://console.firebase.google.com
2. Firebase Admin SDK credentials
3. Firestore database enabled

## Firebase Console Setup

### Step 1: Create Firebase Project

1. Go to https://console.firebase.google.com
2. Click "Add project"
3. Enter project name (e.g., "pocketllm-portal")
4. Follow the setup wizard

### Step 2: Enable Authentication

1. In Firebase Console, go to **Authentication**
2. Click "Get Started"
3. Enable sign-in methods you want:
   - Email/Password
   - Google
   - GitHub
   - etc.

### Step 3: Enable Cloud Firestore

1. In Firebase Console, go to **Firestore Database**
2. Click "Create database"
3. Choose **Start in test mode** (for development)
   - Production mode rules:
   ```
   rules_version = '2';
   service cloud.firestore {
     match /databases/{database}/documents {
       match /users/{userId} {
         allow read, write: if request.auth != null && request.auth.uid == userId;
       }
       match /sessions/{sessionId} {
         allow read, write: if request.auth != null && 
                              get(/databases/$(database)/documents/sessions/$(sessionId)).data.user_id == request.auth.uid;
       }
     }
   }
   ```
4. Select location (e.g., us-central)

### Step 4: Generate Service Account Key

1. Go to **Project Settings** (gear icon) → **Service accounts**
2. Click "Generate new private key"
3. Download the JSON file
4. Save as `firebase-credentials.json` in backend directory

## Backend Configuration

### Option 1: Using JSON File

Place `firebase-credentials.json` in the backend directory:

```
backend/
├── app/
├── firebase-credentials.json  ← Place here
├── run.py
└── requirements.txt
```

### Option 2: Using Environment Variable

Set the `FIREBASE_CREDENTIALS` environment variable with the JSON content:

```bash
export FIREBASE_CREDENTIALS='{"type": "service_account", "project_id": "...", ...}'
```

Or set the path:

```bash
export FIREBASE_CREDENTIALS_PATH="/path/to/firebase-credentials.json"
```

### Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

## Frontend Firebase Setup

### Step 1: Get Firebase Config

1. In Firebase Console, go to **Project Settings**
2. Scroll down to "Your apps"
3. Click "Add app" → Web (</>) icon
4. Register app with nickname (e.g., "pocketllm-web")
5. Copy the Firebase config object

### Step 2: Create Firebase Config File

Create `src/config/firebase.js` in the frontend:

```javascript
import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';

const firebaseConfig = {
  apiKey: "YOUR_API_KEY",
  authDomain: "YOUR_PROJECT_ID.firebaseapp.com",
  projectId: "YOUR_PROJECT_ID",
  storageBucket: "YOUR_PROJECT_ID.appspot.com",
  messagingSenderId: "YOUR_MESSAGING_SENDER_ID",
  appId: "YOUR_APP_ID"
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
```

### Step 3: Install Firebase SDK

```bash
cd pocketllm_portal
npm install firebase
```

## API Endpoints

### Authentication

#### Login
```
POST /api/v1/auth/login
Content-Type: application/json

{
  "idToken": "Firebase ID token from frontend"
}

Response:
{
  "success": true,
  "user": {
    "uid": "user_id",
    "email": "user@example.com",
    "name": "User Name",
    "emailVerified": true
  },
  "sessions": [...],  // All user sessions
  "stats": {
    "total_sessions": 5,
    "total_messages": 120
  }
}
```

#### Verify Token
```
POST /api/v1/auth/verify
Content-Type: application/json

{
  "idToken": "Firebase ID token"
}

Response:
{
  "valid": true,
  "user": {...}
}
```

#### Get Profile
```
GET /api/v1/auth/profile
Authorization: Bearer {Firebase ID token}

Response:
{
  "profile": {...},
  "sessions": [...],
  "stats": {...}
}
```

#### Logout
```
POST /api/v1/auth/logout
Authorization: Bearer {Firebase ID token}

Response:
{
  "success": true,
  "message": "Logged out successfully"
}
```

### Protected Endpoints

All these endpoints now require authentication header:

```
Authorization: Bearer {Firebase ID token}
```

- `POST /api/v1/inference` - Send message
- `POST /api/v1/sessions` - Create session
- `GET /api/v1/sessions/<id>` - Get session
- `DELETE /api/v1/sessions/<id>` - Delete session
- `POST /api/v1/sessions/<id>/clear` - Clear history

## Testing

### Test Authentication

```bash
# Get a Firebase ID token from frontend after login
TOKEN="your_firebase_id_token_here"

# Test verify endpoint
curl -X POST http://localhost:5000/api/v1/auth/verify \
  -H "Content-Type: application/json" \
  -d "{\"idToken\": \"$TOKEN\"}"

# Test protected endpoint
curl -X GET http://localhost:5000/api/v1/auth/profile \
  -H "Authorization: Bearer $TOKEN"
```

## Firestore Data Structure

### Users Collection

```
users/
  {uid}/
    - uid: string
    - email: string
    - name: string
    - created_at: timestamp
    - last_login: timestamp
    - session_ids: array
```

### Sessions Collection

```
sessions/
  {session_id}/
    - session_id: string
    - user_id: string
    - created_at: timestamp
    - last_accessed_at: timestamp
    - messages: array
      - messageId: string
      - content: string
      - type: "USER" | "ASSISTANT"
      - timestamp: number
      - isCached: boolean
```

## CORS Configuration

The backend is now configured to handle CORS properly:

- **Development**: Allows all origins (`*`)
- **Production**: Should restrict to your frontend domain

Current CORS settings in `app/__init__.py`:

```python
CORS(app, 
     resources={r"/api/*": {
         "origins": "*",  # Change in production!
         "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
         "allow_headers": ["Content-Type", "Authorization", "Accept"],
     }})
```

### For Production

Update to restrict origins:

```python
CORS(app, 
     resources={r"/api/*": {
         "origins": ["https://your-frontend-domain.com"],
         "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
         "allow_headers": ["Content-Type", "Authorization", "Accept"],
     }})
```

## Troubleshooting

### CORS Errors

If you see CORS errors:

1. Check backend is running on correct port (5000)
2. Verify frontend is making requests to correct URL
3. Check browser console for detailed error
4. Ensure `flask-cors` is installed

### Firebase Auth Errors

1. **"Invalid token"**
   - Token may be expired
   - Check token is sent in Authorization header
   - Verify Firebase credentials are correct

2. **"Firebase not initialized"**
   - Check `firebase-credentials.json` exists
   - Verify file path is correct
   - Check Firebase project settings

3. **"Unauthorized"**
   - User doesn't own the session
   - Token is missing or invalid

### Firestore Errors

1. **"Permission denied"**
   - Check Firestore rules
   - Ensure user is authenticated
   - Verify user owns the resource

2. **"Collection not found"**
   - Collections are created automatically
   - May need to create first document manually

## Environment Variables

Create a `.env` file in backend directory:

```bash
# Flask
FLASK_ENV=development
API_HOST=0.0.0.0
API_PORT=5000

# Firebase
FIREBASE_CREDENTIALS_PATH=firebase-credentials.json
# OR use inline JSON
# FIREBASE_CREDENTIALS='{"type": "service_account", ...}'

# Cache
CACHE_TTL=3600
CACHE_MAX_SIZE_MB=500

# Model
DEFAULT_MODEL=tinyllama-1.1b
```

## Security Best Practices

1. **Never commit firebase-credentials.json to git**
   - Add to `.gitignore`
   - Use environment variables in production

2. **Use proper Firestore security rules**
   - Restrict read/write based on authentication
   - Validate data on server side

3. **Validate tokens on every request**
   - Use `@require_auth` decorator
   - Check token expiration

4. **Sanitize user input**
   - Validate all incoming data
   - Prevent injection attacks

5. **Use HTTPS in production**
   - Never send tokens over HTTP
   - Use SSL certificates

## Migration from Local Storage

If you had local session data, it will now be stored in Firestore:

1. **Old behavior**: Sessions lost on page refresh
2. **New behavior**: Sessions persist across devices and browsers
3. **User can**: Access chat history from any device after login

## Next Steps

1. Set up Firebase project
2. Download service account key
3. Configure frontend with Firebase config
4. Install dependencies (`pip install -r requirements.txt`)
5. Run backend (`python run.py`)
6. Test authentication flow
7. Verify sessions are saved to Firestore
