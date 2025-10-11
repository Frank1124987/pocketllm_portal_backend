"""Inference routes - Support for both authenticated and guest users"""
from flask import Blueprint, request, jsonify, current_app
from app.routes.auth_routes import optional_auth
import time

bp = Blueprint('inference', __name__, url_prefix='/api/v1')

@bp.route('/inference', methods=['POST'])
@optional_auth  # Allow both authenticated and guest users
def inference():
    """
    Handle inference requests with conversation history
    - Authenticated users: Messages saved to Firestore
    - Guest users: Inference only, no data saved
    """
    try:
        # Get user info (None if guest)
        user = getattr(request, 'user', None)
        is_guest = getattr(request, 'is_guest', True)
        
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Extract conversation history
        messages = data.get('messages')
        if not isinstance(messages, list) or len(messages) == 0:
            return jsonify({'error': 'Invalid or empty messages format'}), 400
        
        session_id = data.get('sessionId', 'unknown')
        
        # For authenticated users, verify session ownership
        if not is_guest and session_id != 'unknown':
            uid = user['uid']
            session = current_app.firebase_service.get_session(session_id)
            if session and session.get('user_id') != uid:
                return jsonify({'error': 'Unauthorized - session does not belong to user'}), 403
        
        # Check if model is loaded
        if not current_app.model_manager.is_model_loaded():
            return jsonify({'error': 'Model not loaded'}), 503
        
        start_time = time.time()
        
        # # Check cache (for both authenticated and guest users)
        # cached_response = current_app.cache_manager.get(messages)
        # if cached_response:
        #     latency = (time.time() - start_time) * 1000
            
        #     # Log telemetry
        #     user_type = 'guest' if is_guest else 'authenticated'
        #     current_app.telemetry_service.log(
        #         'INFO', 
        #         'INFERENCE', 
        #         f'Cache hit for {user_type} user, session: {session_id}'
        #     )
            
        #     return jsonify({
        #         'responseId': f'resp_{int(time.time())}',
        #         'response': cached_response,
        #         'latency': round(latency, 2),
        #         'isCached': True,
        #         'tokens': len(cached_response.split()),
        #         'isGuest': is_guest
        #     }), 200
        
        # Generate inference using the model
        # from app.services.inference_service import InferenceService
        # inference_service = InferenceService(current_app.model_manager)
        response = "got it"
        
        latency = (time.time() - start_time) * 1000
        
        # Cache the response (for all users)
        current_app.cache_manager.put(messages, response)
        
        # Log telemetry
        # user_type = 'guest' if is_guest else 'authenticated'
        # current_app.telemetry_service.log(
        #     'INFO',
        #     'INFERENCE',
        #     f'Generated response for {user_type} user, session: {session_id}, latency: {latency:.2f}ms'
        # )
        
        # Save messages to Firestore ONLY for authenticated users
        if not is_guest and session_id != 'unknown':
            try:
                # Get last user message
                last_user_msg = None
                for msg in reversed(messages):
                    if msg.get('role') == 'user':
                        last_user_msg = msg.get('content')
                        break
                
                if last_user_msg:
                    # Create user message object
                    user_message = {
                        'messageId': f'msg_{int(time.time())}',
                        'content': last_user_msg,
                        'type': 'USER',
                        'timestamp': time.time(),
                        'isCached': False
                    }
                    
                    # Create assistant message object
                    assistant_message = {
                        'messageId': f'msg_{int(time.time()) + 1}',
                        'content': response,
                        'type': 'ASSISTANT',
                        'timestamp': time.time(),
                        'isCached': False
                    }
                    
                    # Save to Firestore
                    current_app.firebase_service.add_message_to_session(session_id, user_message)
                    current_app.firebase_service.add_message_to_session(session_id, assistant_message)
                    
                    # Update access time
                    current_app.firebase_service.update_session_access_time(session_id)
                    
                    current_app.telemetry_service.log(
                        'INFO',
                        'STORAGE',
                        f'Messages saved to Firestore for session: {session_id}'
                    )
            except Exception as e:
                # Don't fail the request if storage fails
                current_app.telemetry_service.log_error(
                    'STORAGE',
                    f'Failed to save messages to Firestore: {str(e)}'
                )
        elif is_guest:
            current_app.telemetry_service.log(
                'DEBUG',
                'STORAGE',
                f'Guest user - messages not saved to Firestore'
            )
        
        return jsonify({
            'responseId': f'resp_{int(time.time())}',
            'response': response,
            'latency': round(latency, 2),
            'isCached': False,
            'tokens': len(response.split()),
            'conversationLength': len(messages),
            'isGuest': is_guest
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('INFERENCE', str(e))
        return jsonify({
            'error': 'Inference failed',
            'message': str(e)
        }), 500
