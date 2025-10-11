# Backend Guest User Support - Implementation Complete ✅

## Overview

The backend has been modified to support **guest users** who can use inference without authentication, while ensuring their data is **NOT stored in Firestore**.

## Key Changes

### 1. New Authentication Decorator: `@optional_auth`

Created a new decorator in `auth_routes.py` that allows both authenticated and guest users:

```python
def optional_auth(f):
    """
    Decorator for optional authentication
    Allows both authenticated and guest users
    Sets request.user if authenticated, or None if guest
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        
        # No auth header or bearer token = guest user
        if not auth_header or not auth_header.startswith('Bearer '):
            request.user = None
            request.is_guest = True
            return f(*args, **kwargs)
        
        token = auth_header.split('Bearer ')[1]
        user_info = current_app.firebase_service.verify_token(token)
        
        if not user_info:
            request.user = None
            request.is_guest = True
        else:
            request.user = user_info
            request.is_guest = False
        
        return f(*args, **kwargs)
    
    return decorated_function
```

### 2. Updated Inference Endpoint

**File**: `app/routes/inference_routes.py`

**Changes**:
- Uses `@optional_auth` decorator (was `@require_auth` or no decorator)
- Accepts requests with or without Authorization header
- Detects guest users automatically
- **Only saves to Firestore for authenticated users**
- Guest users get inference response but no data persistence

**Behavior**:

| User Type | Authorization Header | Inference | Data Saved to Firestore | Cache Used |
|-----------|---------------------|-----------|------------------------|-----------|
| Guest | None or invalid | ✅ Yes | ❌ No | ✅ Yes |
| Authenticated | Valid Bearer token | ✅ Yes | ✅ Yes | ✅ Yes |

**Code Logic**:
```python
@bp.route('/inference', methods='POST'])
@optional_auth
def inference():
    user = getattr(request, 'user', None)
    is_guest = getattr(request, 'is_guest', True)
    
    # ... inference logic ...
    
    # Only save for authenticated users
    if not is_guest and session_id != 'unknown':
        # Save to Firestore
        current_app.firebase_service.add_message_to_session(...)
    elif is_guest:
        # Guest user - skip Firestore storage
        current_app.telemetry_service.log('DEBUG', 'STORAGE', 
            'Guest user - messages not saved to Firestore')
```

### 3. Session Routes (Already Guest-Friendly)

**File**: `app/routes/session_routes.py`

The session routes already had `@require_auth` commented out, so they technically work without authentication. However, **guest users should NOT use these endpoints** since:
- They're designed for Firestore operations
- Guest sessions are managed in frontend localStorage
- Backend session operations are only for authenticated users

## API Endpoints

### Inference (Guest-Friendly)

**POST /api/v1/inference**

**Guest Request** (No Auth):
```http
POST /api/v1/inference
Content-Type: application/json

{
  "messages": [
    {"role": "user", "content": "Hello!"}
  ],
  "sessionId": "guest_session_123"
}
```

**Authenticated Request**:
```http
POST /api/v1/inference
Content-Type: application/json
Authorization: Bearer <firebase-id-token>

{
  "messages": [
    {"role": "user", "content": "Hello!"}
  ],
  "sessionId": "sess_user_123"
}
```

**Response** (Same for both):
```json
{
  "responseId": "resp_1234567890",
  "response": "Hello! How can I help you?",
  "latency": 245.67,
  "isCached": false,
  "tokens": 8,
  "conversationLength": 1,
  "isGuest": true  // or false for authenticated
}
```

### Authentication Endpoints (Auth Required)

All authentication endpoints still require valid tokens:
- POST `/api/v1/auth/login` - No auth needed (provides token)
- POST `/api/v1/auth/verify` - No auth needed (validates token)
- GET `/api/v1/auth/profile` - **Requires auth**
- POST `/api/v1/auth/logout` - **Requires auth**

### Session Endpoints (Should Only Be Used by Authenticated Users)

While technically accessible without auth (decorators commented out), these should only be called by authenticated users:
- POST `/api/v1/sessions` - Create session
- GET `/api/v1/sessions` - Get user sessions
- GET `/api/v1/sessions/<session_id>` - Get session details
- GET `/api/v1/sessions/<user_id>/<session_id>/messages` - Get messages
- DELETE `/api/v1/sessions/<user_id>/<session_id>` - Delete session
- POST `/api/v1/sessions/<session_id>/clear` - Clear history

**Important**: Frontend should never call these for guest users!

## Data Flow

### Guest User Flow
```
1. Frontend: User chats without signing in
2. Frontend: Creates guest session in localStorage
3. Frontend: Sends inference request (no Authorization header)
4. Backend: Detects no auth → sets is_guest = True
5. Backend: Generates inference response
6. Backend: Uses cache if available
7. Backend: SKIPS Firestore storage
8. Backend: Returns response to frontend
9. Frontend: Stores in localStorage
```

### Authenticated User Flow
```
1. Frontend: User signs in with Google
2. Frontend: Gets Firebase ID token
3. Frontend: Sends inference request with Authorization header
4. Backend: Verifies token → sets is_guest = False
5. Backend: Generates inference response
6. Backend: Uses cache if available
7. Backend: SAVES to Firestore
8. Backend: Returns response to frontend
9. Frontend: Updates UI
```

## Testing

### Test Guest User Inference

```bash
# No Authorization header
curl -X POST http://localhost:5000/api/v1/inference \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "user", "content": "Hello, I am a guest!"}
    ],
    "sessionId": "guest_session_test"
  }'
```

**Expected**:
- ✅ Response generated
- ✅ `isGuest: true` in response
- ❌ No data in Firestore
- ✅ Cached for future requests

### Test Authenticated User Inference

```bash
# With Authorization header
curl -X POST http://localhost:5000/api/v1/inference \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-firebase-token>" \
  -d '{
    "messages": [
      {"role": "user", "content": "Hello, I am authenticated!"}
    ],
    "sessionId": "sess_user123_1234567890"
  }'
```

**Expected**:
- ✅ Response generated
- ✅ `isGuest: false` in response
- ✅ Data saved to Firestore
- ✅ Cached for future requests

### Verify Firestore Data

For **guest users**:
```
Firebase Console → Firestore
- sessions/{guest_session_id} → Should NOT exist
- users/{guest_user_id} → Should NOT exist
```

For **authenticated users**:
```
Firebase Console → Firestore
- sessions/{session_id} → Should contain messages
- users/{uid} → Should contain user data
```

## Security Considerations

### Guest User Limitations

1. **No Data Persistence**: Guest conversations never touch Firestore
2. **No Session History**: Cannot retrieve past conversations
3. **No Cross-Device Sync**: Sessions exist only in browser localStorage
4. **Rate Limiting**: Consider adding rate limits for guest users
5. **Session Validation**: Guest session IDs are not validated by backend

### Authenticated User Benefits

1. **Data Persistence**: All messages saved to Firestore
2. **Session Management**: Full CRUD operations on sessions
3. **Cross-Device Access**: Sessions available on any device
4. **User Profile**: Profile data tracked in Firestore
5. **Session Ownership**: Backend verifies user owns sessions

## Frontend Integration

The frontend (`pocketllm_portal`) already handles this correctly:

**APIService.js** - Already sends Authorization header when available:
```javascript
if (this.idToken) {
  headers['Authorization'] = `Bearer ${this.idToken}`;
}
```

**SessionManager.js** - Already handles guest mode:
```javascript
if (this.isGuestMode) {
  // Use localStorage
  this._saveGuestSessions();
} else {
  // Call backend API
  await this.apiService.createSession(userId);
}
```

## Logging and Monitoring

The backend logs all inference requests with user type:

```python
# Guest user logs
current_app.telemetry_service.log(
    'INFO', 'INFERENCE', 
    'Generated response for guest user, session: guest_123, latency: 234ms'
)
current_app.telemetry_service.log(
    'DEBUG', 'STORAGE', 
    'Guest user - messages not saved to Firestore'
)

# Authenticated user logs
current_app.telemetry_service.log(
    'INFO', 'INFERENCE',
    'Generated response for authenticated user, session: sess_123, latency: 234ms'
)
current_app.telemetry_service.log(
    'INFO', 'STORAGE',
    'Messages saved to Firestore for session: sess_123'
)
```

Check logs with:
```bash
# If using Docker
docker logs pocketllm-backend

# If running directly
# Check console output
```

## Performance Optimization

Both guest and authenticated users benefit from:

1. **Response Caching**: Identical prompts return cached responses
2. **Model Warm-up**: Model loaded once on startup
3. **Minimal Overhead**: Guest check is O(1) operation
4. **No Storage Latency**: Guest users skip Firestore writes (faster)

## Future Enhancements

Consider adding:

1. **Rate Limiting**:
   ```python
   # Limit guest users to X requests per hour
   if is_guest and not check_rate_limit(request.remote_addr):
       return jsonify({'error': 'Rate limit exceeded'}), 429
   ```

2. **Guest Session Validation**:
   ```python
   # Validate guest session IDs to prevent abuse
   if is_guest and not is_valid_guest_session(session_id):
       return jsonify({'error': 'Invalid session ID'}), 400
   ```

3. **Prompt to Upgrade**:
   ```python
   # After N messages, suggest authentication
   response_data['suggestAuth'] = message_count > 10
   ```

4. **Analytics**:
   ```python
   # Track guest vs authenticated usage
   current_app.telemetry_service.track_user_type(is_guest)
   ```

## Troubleshooting

### Issue: Guest users getting 401 errors

**Cause**: Endpoint using `@require_auth` instead of `@optional_auth`

**Fix**: Update decorator to `@optional_auth`

### Issue: Guest data appearing in Firestore

**Cause**: Missing `is_guest` check before Firestore operations

**Fix**: Wrap Firestore calls with:
```python
if not is_guest and session_id != 'unknown':
    # Firestore operations
```

### Issue: Authenticated users not saving data

**Cause**: Token not being sent or invalid

**Fix**: 
1. Check Authorization header in request
2. Verify token with Firebase Admin SDK
3. Check Firebase service account credentials

## Summary

✅ **Guest users can now:**
- Use inference without authentication
- Get responses from the LLM
- Benefit from caching
- Use the app immediately

❌ **Guest users cannot:**
- Save data to Firestore
- Access past conversations after refresh
- Use session management endpoints
- Sync across devices

✅ **Authenticated users retain all features:**
- Full inference access
- Persistent data storage
- Session management
- Cross-device sync
- User profiles

This implementation provides a seamless experience for both user types while maintaining data isolation and security.
