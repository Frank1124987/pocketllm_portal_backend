"""Inference routes - Updated for Firebase integration"""
from flask import Blueprint, request, jsonify, current_app
from app.routes.auth_routes import require_auth
import time

bp = Blueprint('inference', __name__, url_prefix='/api/v1')

@bp.route('/inference', methods=['POST'])
# @require_auth
def inference():
    """Handle inference requests with conversation history (requires authentication)"""
    try:
        
        # uid = request.user['uid']
        data = request.get_json()
        print("cur message ---------", data)


        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Extract conversation history
        messages = data.get('messages')
        print("cur message ---------", messages)
        # if not isinstance(messages, list):
        #     return jsonify({'error': 'Invalid messages format'}), 400
        
        session_id = data.get('sessionId', 'unknown')
        
        # # Verify user owns this session
        # if session_id != 'unknown':
        #     session = current_app.firebase_service.get_session(session_id)
        #     if session and session.get('user_id') != uid:
        #         return jsonify({'error': 'Unauthorized - session does not belong to user'}), 403
        
        # # Check if model is loaded
        # if not current_app.model_manager.is_model_loaded():
        #     return jsonify({'error': 'Model not loaded'}), 503
        
        start_time = time.time()
        
        # Check cache
        # cached_response = current_app.cache_manager.get(messages)
        # if cached_response:
        #     latency = (time.time() - start_time) * 1000
        #     current_app.telemetry_service.log_inference_request(
        #         session_id, len(messages), len(cached_response), latency, True
        #     )
            
        #     return jsonify({
        #         'responseId': f'resp_{int(time.time())}',
        #         'response': cached_response,
        #         'latency': round(latency, 2),
        #         'isCached': True,
        #         'tokens': len(cached_response.split())
        #     }), 200
        
        # Generate inference
        # from app.services.inference_service import InferenceService
        response = "got it"
        
        latency = (time.time() - start_time) * 1000
        
        # Cache the response
        # current_app.cache_manager.put(messages, response)
        
        # Log telemetry
        # current_app.telemetry_service.log_inference_request(
        #     session_id, len(messages), len(response), latency, False
        # )
        
        # Save messages to Firestore if session exists
        if session_id != 'unknown':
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
        
        return jsonify({
            'responseId': f'resp_{int(time.time())}',
            'response': response,
            'latency': round(latency, 2),
            'isCached': False,
            'tokens': len(response.split()),
            'conversationLength': len(messages)
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('INFERENCE', str(e))
        return jsonify({'error': 'Inference failed', 'message': str(e)}), 500
