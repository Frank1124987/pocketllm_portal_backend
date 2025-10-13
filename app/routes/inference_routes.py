"""Inference routes - Support for both authenticated and guest users with Ollama and caching"""
from flask import Blueprint, request, jsonify, current_app
from app.routes.auth_routes import optional_auth
from app.services.inference_service import InferenceService
import time

bp = Blueprint('inference', __name__, url_prefix='/api/v1')

# Initialize Ollama inference service
# You can configure the model and URL via environment variables
import os
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'deepseek-r1:1.5b')
OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://localhost:11434')

inference_service = InferenceService(model_name=OLLAMA_MODEL, ollama_url=OLLAMA_URL)

@bp.route('/inference', methods=['POST'])
@optional_auth  # Allow both authenticated and guest users
def inference():
    """
    Handle inference requests with conversation history using Ollama
    - Authenticated users: Messages saved to Firestore
    - Guest users: Inference only, no data saved
    - Caching: Responses cached for both user types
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
        parameters = data.get('parameters', {})
        cache_ttl = parameters.get('cache_ttl', 3600)  # Default 1 hour
        
        # For authenticated users, verify session ownership
        if not is_guest and session_id != 'unknown':
            uid = user['uid']
            session = current_app.firebase_service.get_session(session_id)
            if session and session.get('user_id') != uid:
                return jsonify({'error': 'Unauthorized - session does not belong to user'}), 403
        
        start_time = time.time()
        
        # Check cache first (for both authenticated and guest users)
        response = current_app.cache_service.get_cached_inference(messages)
        flag = False
        if response:
            flag = True
            latency = (time.time() - start_time) * 1000
            
            user_type = 'guest' if is_guest else 'authenticated'
            current_app.telemetry_service.log(
                'INFO', 
                'CACHE', 
                f'Cache HIT for {user_type} user, session: {session_id}'
            )
            
            # return jsonify({
            #     'responseId': f'resp_{int(time.time())}',
            #     'response': response,
            #     'latency': round(latency, 2),
            #     'isCached': True,
            #     'tokens': len(response.split()),
            #     'isGuest': is_guest,
            #     'model': OLLAMA_MODEL
            # }), 200
        else: 
            # Cache miss - generate new response
            user_type = 'guest' if is_guest else 'authenticated'
            current_app.telemetry_service.log(
                'INFO',
                'CACHE',
                f'Cache MISS for {user_type} user, generating response...'
            )
            
            # Generate inference using Ollama
            response = inference_service.generate(messages, parameters)
            
            latency = (time.time() - start_time) * 1000
            
            # Cache the response for future requests
            current_app.cache_service.cache_inference(messages, response, cache_ttl)
            
            current_app.telemetry_service.log(
                'INFO',
                'INFERENCE',
                f'Generated response for {user_type}, session: {session_id}, '
                f'latency: {latency:.2f}ms, model: {OLLAMA_MODEL}, cached for {cache_ttl}s'
            )
        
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
                        'isCached': flag
                    }
                    
                    # Create assistant message object
                    assistant_message = {
                        'messageId': f'msg_{int(time.time()) + 1}',
                        'content': response,
                        'type': 'ASSISTANT',
                        'timestamp': time.time(),
                        'isCached': flag,
                        'model': OLLAMA_MODEL
                    }
                    
                    # Save to Firestore
                    current_app.firebase_service.add_message_to_session(session_id, user_message)
                    current_app.firebase_service.add_message_to_session(session_id, assistant_message)
                    
                    # Update access time
                    current_app.firebase_service.update_session_access_time(session_id)
            except Exception as e:
                # Don't fail the request if storage fails
                current_app.telemetry_service.log_error(
                    'STORAGE',
                    f'Failed to save messages to Firestore: {str(e)}'
                )
        
        return jsonify({
            'responseId': f'resp_{int(time.time())}',
            'response': response,
            'latency': round(latency, 2),
            'isCached': flag,
            'tokens': len(response.split()),
            'conversationLength': len(messages),
            'isGuest': is_guest,
            'model': OLLAMA_MODEL
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('INFERENCE', str(e))
        return jsonify({
            'error': 'Inference failed',
            'message': str(e)
        }), 500

@bp.route('/inference/health', methods=['GET'])
def inference_health():
    """Check if Ollama is accessible and which model is loaded"""
    try:
        is_connected = inference_service.check_ollama_connection()
        
        if is_connected:
            return jsonify({
                'status': 'healthy',
                'ollama_url': OLLAMA_URL,
                'model': OLLAMA_MODEL,
                'message': f'Connected to Ollama at {OLLAMA_URL}'
            }), 200
        else:
            return jsonify({
                'status': 'unhealthy',
                'ollama_url': OLLAMA_URL,
                'model': OLLAMA_MODEL,
                'message': f'Cannot connect to Ollama at {OLLAMA_URL}'
            }), 503
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'ollama_url': OLLAMA_URL,
            'model': OLLAMA_MODEL,
            'error': str(e)
        }), 500

@bp.route('/inference/models', methods=['GET'])
def list_models():
    """List available Ollama models"""
    try:
        import requests
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        response.raise_for_status()
        
        models_data = response.json()
        models = [model['name'] for model in models_data.get('models', [])]
        
        return jsonify({
            'models': models,
            'current_model': OLLAMA_MODEL,
            'ollama_url': OLLAMA_URL
        }), 200
    
    except Exception as e:
        return jsonify({
            'error': 'Failed to list models',
            'message': str(e)
        }), 500

@bp.route('/cache/stats', methods=['GET'])
def cache_stats():
    """Get cache statistics"""
    try:
        stats = current_app.cache_service.get_stats()
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({
            'error': 'Failed to get cache stats',
            'message': str(e)
        }), 500

@bp.route('/cache/clear', methods=['POST'])
def clear_cache():
    """Clear inference cache"""
    try:
        current_app.cache_service.clear_namespace('inference')
        current_app.telemetry_service.log('INFO', 'CACHE', 'Inference cache cleared')
        
        return jsonify({
            'message': 'Cache cleared successfully'
        }), 200
    except Exception as e:
        return jsonify({
            'error': 'Failed to clear cache',
            'message': str(e)
        }), 500

@bp.route('/cache/config', methods=['POST'])
def update_cache_config():
    """Update cache configuration"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Update max size
        if 'maxSize' in data:
            max_size = int(data['maxSize'])
            if max_size < 10 or max_size > 100000:
                return jsonify({'error': 'Invalid max_size (must be 10-100000)'}), 400
            current_app.cache_service.max_size = max_size
        
        # Update default TTL
        if 'ttl' in data:
            ttl = int(data['ttl'])
            if ttl < 60 or ttl > 86400:
                return jsonify({'error': 'Invalid TTL (must be 60-86400 seconds)'}), 400
            current_app.cache_service.default_ttl = ttl
        
        current_app.telemetry_service.log(
            'INFO', 
            'CACHE', 
            f'Cache config updated - max_size: {current_app.cache_service.max_size}, '
            f'default_ttl: {current_app.cache_service.default_ttl}'
        )
        
        return jsonify({
            'message': 'Cache configuration updated successfully',
            'config': {
                'max_size': current_app.cache_service.max_size,
                'default_ttl': current_app.cache_service.default_ttl
            }
        }), 200
    except ValueError as e:
        return jsonify({
            'error': 'Invalid value',
            'message': str(e)
        }), 400
    except Exception as e:
        return jsonify({
            'error': 'Failed to update cache config',
            'message': str(e)
        }), 500

@bp.route('/cache/config', methods=['GET'])
def get_cache_config():
    """Get current cache configuration"""
    try:
        return jsonify({
            'max_size': current_app.cache_service.max_size,
            'default_ttl': current_app.cache_service.default_ttl
        }), 200
    except Exception as e:
        return jsonify({
            'error': 'Failed to get cache config',
            'message': str(e)
        }), 500

@bp.route('/dev/inference', methods=['POST'])
def dev_inference():
    """ 
    Direct inference endpoint for developers
    - Requires authentication (Firebase ID token)
    - No session management - pure inference only
    - No Firestore storage
    - Caching still works
    - Ideal for API integrations and testing
    
    Request:
    {
        "messages": [
            {"role": "user", "content": "Your prompt here"}
        ],
        "parameters": {
            "temperature": 0.7,
            "max_tokens": 256,
            "cache_ttl": 3600
        }
    }
    """
    try:
        # Require authentication for dev endpoint
        auth_header = request.headers.get('Authorization')
        
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Authentication required'}), 401
        
        token = auth_header.split('Bearer ')[1]
        user_info = current_app.firebase_service.verify_token(token)
        
        if not user_info:
            return jsonify({'error': 'Invalid token'}), 401
        
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Extract messages
        messages = data.get('messages')
        if not isinstance(messages, list) or len(messages) == 0:
            return jsonify({'error': 'Invalid or empty messages format'}), 400
        
        # Validate message format
        for msg in messages:
            if 'role' not in msg or 'content' not in msg:
                return jsonify({'error': 'Each message must have "role" and "content" fields'}), 400
            if msg['role'] not in ['user', 'assistant', 'system']:
                return jsonify({'error': 'Invalid message role. Must be "user", "assistant", or "system"'}), 400
        
        parameters = data.get('parameters', {})
        
        start_time = time.time()
        

        # Cache miss - generate new response
        current_app.telemetry_service.log(
            'INFO',
            'DEV_API',
            f'Cache MISS for developer endpoint, generating response for {user_info["email"]}'
        )
        
        # Generate inference using Ollama
        response = inference_service.generate(messages, parameters)
        
        latency = (time.time() - start_time) * 1000
        
        current_app.telemetry_service.log(
            'INFO',
            'DEV_API',
            f'Developer inference completed, user: {user_info["email"]}, '
            f'latency: {latency:.2f}ms, model: {OLLAMA_MODEL}'
        )
        
        return jsonify({
            'response': response,
            'latency': round(latency, 2),
            'tokens': len(response.split()),
            'model': OLLAMA_MODEL,
            'user': user_info['email']
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('DEV_API', str(e))
        return jsonify({
            'error': 'Inference failed',
            'message': str(e)
        }), 500