"""Authentication routes - Firebase Authentication integration with Guest Support"""
from flask import Blueprint, request, jsonify, current_app
from functools import wraps

bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')

def require_auth(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'No token provided'}), 401
        
        token = auth_header.split('Bearer ')[1]
        
        # Verify token with Firebase
        user_info = current_app.firebase_service.verify_token(token)
        
        if not user_info:
            return jsonify({'error': 'Invalid token'}), 401
        
        # Attach user info to request
        request.user = user_info
        return f(*args, **kwargs)
    
    return decorated_function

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
        
        # Verify token with Firebase
        user_info = current_app.firebase_service.verify_token(token)
        
        if not user_info:
            # Invalid token - treat as guest
            request.user = None
            request.is_guest = True
        else:
            # Valid token - authenticated user
            request.user = user_info
            request.is_guest = False
        
        return f(*args, **kwargs)
    
    return decorated_function

@bp.route('/login', methods=['POST'])
def login():
    """
    Login endpoint - Verify Firebase token and create/update user
    
    Request:
    {
        "idToken": "Firebase ID token from frontend"
    }
    """
    try:
        data = request.get_json()
        id_token = data.get('idToken')
        
        if not id_token:
            return jsonify({'error': 'No token provided'}), 400
        
        # Verify token
        user_info = current_app.firebase_service.verify_token(id_token)
        
        if not user_info:
            return jsonify({'error': 'Invalid token'}), 401
        
        uid = user_info['uid']
        
        # Create or update user in Firestore
        current_app.firebase_service.create_or_update_user(uid, user_info)
        
        # Get user sessions
        sessions = current_app.firebase_service.get_user_sessions(uid)
        
        # Get user stats
        stats = current_app.firebase_service.get_user_stats(uid)
        
        # Log login
        current_app.telemetry_service.log('INFO', 'AUTH', f'User logged in: {user_info["email"]}')
        
        return jsonify({
            'success': True,
            'user': {
                'uid': uid,
                'email': user_info['email'],
                'name': user_info.get('name', ''),
                'emailVerified': user_info.get('email_verified', False),
                'photoURL': user_info.get('picture', '')
            },
            'sessions': sessions,
            'stats': stats
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('AUTH', str(e))
        return jsonify({'error': 'Login failed', 'message': str(e)}), 500

@bp.route('/verify', methods=['POST'])
def verify_token():
    """
    Verify token endpoint - Check if token is still valid
    
    Request:
    {
        "idToken": "Firebase ID token"
    }
    """
    try:
        data = request.get_json()
        id_token = data.get('idToken')
        
        if not id_token:
            return jsonify({'error': 'No token provided'}), 400
        
        user_info = current_app.firebase_service.verify_token(id_token)
        
        if not user_info:
            return jsonify({'valid': False}), 200
        
        return jsonify({
            'valid': True,
            'user': {
                'uid': user_info['uid'],
                'email': user_info['email'],
                'name': user_info.get('name', '')
            }
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('AUTH', str(e))
        return jsonify({'valid': False}), 200

@bp.route('/profile', methods=['GET'])
@require_auth
def get_profile():
    """Get user profile (requires authentication)"""
    try:
        uid = request.user['uid']
        
        # Get user profile from Firestore
        profile = current_app.firebase_service.get_user_profile(uid)
        
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404
        
        # Get user sessions
        sessions = current_app.firebase_service.get_user_sessions(uid)
        
        # Get stats
        stats = current_app.firebase_service.get_user_stats(uid)
        
        return jsonify({
            'profile': profile,
            'sessions': sessions,
            'stats': stats
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('AUTH', str(e))
        return jsonify({'error': 'Failed to get profile'}), 500

@bp.route('/logout', methods=['POST'])
@require_auth
def logout():
    """Logout endpoint"""
    try:
        uid = request.user['uid']
        email = request.user.get('email', 'unknown')
        
        current_app.telemetry_service.log('INFO', 'AUTH', f'User logged out: {email}')
        
        return jsonify({'success': True, 'message': 'Logged out successfully'}), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('AUTH', str(e))
        return jsonify({'error': 'Logout failed'}), 500
