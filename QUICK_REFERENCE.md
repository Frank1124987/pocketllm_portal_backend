# Firebase Integration - Quick Reference

## 🚀 Quick Start

### Backend Setup (3 Steps)
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Add Firebase credentials
# Place firebase-credentials.json in backend/

# 3. Start server
python run.py
```

### Frontend Setup (Coming Soon)
```bash
npm install firebase
# Configure src/config/firebase.js
# Implement authentication UI
```

## 📡 API Quick Reference

### Authentication
```
POST /api/v1/auth/login          - Login with Firebase token
POST /api/v1/auth/verify         - Verify token validity
GET  /api/v1/auth/profile        - Get user profile (auth required)
GET  /api/v1/auth/sessions       - Get user sessions (auth required)
POST /api/v1/auth/logout         - Logout (auth required)
```

### Protected Endpoints (Require: Authorization: Bearer {token})
```
POST   /api/v1/inference              - Send message
POST   /api/v1/sessions               - Create session
GET    /api/v1/sessions/<id>          - Get session
DELETE /api/v1/sessions/<id>          - Delete session
POST   /api/v1/sessions/<id>/clear    - Clear history
```

## 🔑 Authentication Header

All protected endpoints require:
```
Authorization: Bearer {Firebase_ID_Token}
```

## 💾 Firestore Collections

```
users/
  {uid}/
    - email, name, created_at, last_login, session_ids[]

sessions/
  {session_id}/
    - user_id, created_at, last_accessed_at, messages[]
```

## 🔒 CORS Fixed

Backend now properly handles CORS:
- ✅ Allows all origins (development)
- ✅ Handles preflight OPTIONS requests
- ✅ Returns proper CORS headers
- ⚠️ Change to specific origin in production!

## 🧪 Testing

```bash
# Test CORS
curl -X GET http://localhost:5000/api/v1/health -H "Origin: http://localhost:3000" -v

# Test with authentication
TOKEN="your_firebase_token"
curl -X GET http://localhost:5000/api/v1/auth/profile -H "Authorization: Bearer $TOKEN"
```

## 📝 Changed Files

```
backend/
├── app/
│   ├── __init__.py                  ← CORS configuration
│   ├── services/
│   │   └── firebase_service.py      ← NEW (350 lines)
│   └── routes/
│       ├── auth_routes.py           ← NEW (180 lines)
│       ├── inference_routes.py      ← Updated (auth required)
│       └── session_routes.py        ← Updated (Firestore)
├── requirements.txt                 ← Added firebase-admin
├── .gitignore                       ← NEW
└── FIREBASE_SETUP.md               ← NEW (complete guide)
```

## ⚠️ Important Notes

1. **Firebase Credentials**: Never commit to git!
2. **CORS in Production**: Restrict to your frontend domain
3. **Firestore Rules**: Set up security rules before production
4. **Token Expiration**: Tokens expire after 1 hour by default
5. **Session Ownership**: Backend verifies on every request

## 🎯 Next Steps

1. [ ] Set up Firebase project
2. [ ] Download credentials
3. [ ] Test backend authentication
4. [ ] Implement frontend Firebase Auth
5. [ ] Test end-to-end flow
6. [ ] Set up Firestore security rules
7. [ ] Deploy to production

## 📚 Full Documentation

- `FIREBASE_SETUP.md` - Complete setup guide
- `IMPLEMENTATION_SUMMARY.md` - Full integration details
- Backend README - API documentation
