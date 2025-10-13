"""
PocketLLM Portal - Flask Backend with Firebase Integration
Main application entry point
"""

from flask import Flask, request
from flask_cors import CORS
from app.services.cache_service import CacheService
from app.services.model_manager import ModelManager
from app.services.telemetry_service import TelemetryService
from app.services.firebase_service import FirebaseService

def create_app():
    """Application factory"""
    app = Flask(__name__)
    app.config['JSON_SORT_KEYS'] = False
    
    # Configure CORS - Allow all origins for development
    # In production, restrict to your actual frontend domain
    CORS(app, 
         resources={r"/api/*": {
             "origins": "*",  # Allow all origins for development
             "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
             "allow_headers": ["Content-Type", "Authorization", "Accept"],
             "expose_headers": ["Content-Type", "Authorization"],
             "supports_credentials": False,
             "max_age": 3600
         }})
    
    # Initialize cache service
    print("Initializing Cache Service...")
    app.cache_service = CacheService(max_size=1000, default_ttl=3600)
    print("✓ Cache Service initialized")
    
    # Initialize Firebase Service
    print("Initializing Firebase Service...")
    try:
        app.firebase_service = FirebaseService()
        print("✓ Firebase Service initialized")
    except Exception as e:
        print(f"✗ Firebase Service failed to initialize: {e}")
        print("  Continuing without Firebase - authentication will not work!")
        app.firebase_service = None
    
    # Initialize other global services
    app.model_manager = ModelManager()
    app.telemetry_service = TelemetryService()
    
    # Load default model
    try:
        app.model_manager.load_model('tinyllama-1.1b')
        app.telemetry_service.log('INFO', 'SYSTEM', 'Default model loaded successfully')
    except Exception as e:
        app.telemetry_service.log('ERROR', 'SYSTEM', f'Failed to load default model: {str(e)}')
    
    # Register blueprints
    from app.routes import health_routes, inference_routes, session_routes, admin_routes, auth_routes
    
    app.register_blueprint(auth_routes.bp)      # Authentication routes
    app.register_blueprint(health_routes.bp)    # Health check
    app.register_blueprint(inference_routes.bp) # Inference
    app.register_blueprint(session_routes.bp)   # Sessions
    app.register_blueprint(admin_routes.bp)     # Admin
    
    @app.before_request
    def before_request():
        """Handle preflight requests"""
        if request.method == 'OPTIONS':
            response = app.make_default_options_response()
            # !TODO: when production, change to actual frontend domain
            response.headers['Access-Control-Allow-Origin'] = 'https://pocketllmportal.netlify.app/'
            response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
            response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, Accept'
            response.headers['Access-Control-Max-Age'] = '3600'
            return response
        
        app.telemetry_service.log('DEBUG', 'API', f'{request.method} {request.path}')
    
    @app.after_request
    def after_request(response):
        """Add CORS headers to all responses"""
        # !TODO: when production, change to actual frontend domain
        response.headers['Access-Control-Allow-Origin'] = 'https://pocketllmportal.netlify.app/'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, Accept'
        return response
    
    app.telemetry_service.log('INFO', 'SYSTEM', 'Application started successfully')
    
    return app

if __name__ == '__main__':
    app = create_app()
    print("=" * 60)
    print("PocketLLM Portal Backend")
    print("=" * 60)
    print("Starting server on http://0.0.0.0:5000")
    print("CORS enabled for all origins (development mode)")
    print("=" * 60)
    app.run(debug=False, host='0.0.0.0', port=8080, threaded=True)
