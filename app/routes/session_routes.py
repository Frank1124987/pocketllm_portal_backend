"""Session routes - Updated for Firebase Firestore"""
from flask import Blueprint, request, jsonify, current_app
from app.routes.auth_routes import require_auth
import time

bp = Blueprint('sessions', __name__, url_prefix='/api/v1')

@bp.route('/sessions', methods=['POST'])
# @require_auth
def create_session():
    """Create a new session (requires authentication)"""
    try:
        uid = request.get_json()['userId']

        session_id = f"sess_{uid}_{int(time.time())}"
        
        # Create session in Firestore

        success = current_app.firebase_service.create_session(uid, session_id)
        
        if not success:
            return jsonify({'error': 'Failed to create session'}), 500
        
        # Get the created session
        session = current_app.firebase_service.get_session(session_id)
        
        current_app.telemetry_service.log('INFO', 'SESSION', f'Session created for user {uid}')
        
        return jsonify({
            'sessionId': session_id,
            'userId': uid,
            'createdAt': session.get('created_at'),
            'messages': []
        }), 201
    
    except Exception as e:
        current_app.telemetry_service.log_error('SESSION', str(e))
        return jsonify({'error': 'Failed to create session'}), 500
    
@bp.route('/sessions', methods=['GET'])
# @require_auth
def get_user_sessions():
    """Get all sessions for authenticated user"""
    try:
        uid = request.args.get('uid')
        sessions = current_app.firebase_service.get_user_sessions(uid)
        
        return jsonify({
            'sessions': sessions,
            'count': len(sessions)
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('AUTH', str(e))
        return jsonify({'error': 'Failed to get sessions'}), 500

@bp.route('/sessions/<session_id>', methods=['GET'])
# @require_auth
def get_session(session_id):
    """Get session details (requires authentication)"""
    try:
        uid = request.user['uid']
        
        # Get session from Firestore
        session = current_app.firebase_service.get_session(session_id)
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        # Verify user owns this session
        if session.get('user_id') != uid:
            return jsonify({'error': 'Unauthorized'}), 403
        
        return jsonify({
            'sessionId': session.get('session_id'),
            'userId': session.get('user_id'),
            'createdAt': session.get('created_at'),
            'lastAccessedAt': session.get('last_accessed_at'),
            'messages': session.get('messages', [])
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('SESSION', str(e))
        return jsonify({'error': 'Failed to get session'}), 500

@bp.route('/sessions/<user_id>/<session_id>/messages', methods=['GET'])
# @require_auth
def get_messages(user_id, session_id):
    """Get all messages in a session (requires authentication)"""
    try:
        uid = user_id
        
        # Get session to verify ownership
        session = current_app.firebase_service.get_session(session_id)
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        if session.get('user_id') != uid:
            return jsonify({'error': 'Unauthorized'}), 403
        
        messages = current_app.firebase_service.get_session_messages(session_id)
        
        return jsonify({
            'sessionId': session_id,
            'messages': messages
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('SESSION', str(e))
        return jsonify({'error': 'Failed to get messages'}), 500

@bp.route('/sessions/<user_id>/<session_id>', methods=['DELETE'])
# @require_auth
def delete_session(user_id, session_id):
    """Delete a session (requires authentication)"""
    try:
        uid = user_id
        
        # Verify ownership
        session = current_app.firebase_service.get_session(session_id)
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        if session.get('user_id') != uid:
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Delete session from Firestore
        success = current_app.firebase_service.delete_session(session_id, uid)
        
        if not success:
            return jsonify({'error': 'Failed to delete session'}), 500
        
        current_app.telemetry_service.log('INFO', 'SESSION', f'Session deleted: {session_id}')
        
        return jsonify({
            'success': True,
            'message': 'Session deleted successfully'
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('SESSION', str(e))
        return jsonify({'error': 'Failed to delete session'}), 500

@bp.route('/sessions/<session_id>/clear', methods=['POST'])
# @require_auth
def clear_history(session_id):
    """Clear message history in a session (requires authentication)"""
    try:
        uid = request.user['uid']
        
        # Verify ownership
        session = current_app.firebase_service.get_session(session_id)
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        if session.get('user_id') != uid:
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Clear history in Firestore
        success = current_app.firebase_service.clear_session_history(session_id)
        
        if not success:
            return jsonify({'error': 'Failed to clear history'}), 500
        
        current_app.telemetry_service.log('INFO', 'SESSION', f'History cleared: {session_id}')
        
        return jsonify({
            'success': True,
            'message': 'History cleared successfully'
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('SESSION', str(e))
        return jsonify({'error': 'Failed to clear history'}), 500
