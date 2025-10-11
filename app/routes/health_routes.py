"""Health check routes"""
from flask import Blueprint, jsonify, current_app
import psutil
import time

bp = Blueprint('health', __name__, url_prefix='/api/v1')

@bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Get system metrics
        cpu_usage = psutil.cpu_percent(interval=0.1)
        memory_info = psutil.virtual_memory()
        memory_usage = memory_info.percent
        
        # Get session and cache info
        sessions_stats = current_app.session_manager.get_stats()
        cache_stats = current_app.cache_manager.get_stats()
        
        # Check if model is loaded
        model_status = current_app.model_manager.get_status()
        
        # Record metrics
        current_app.telemetry_service.record_metric('cpu_usage', cpu_usage)
        current_app.telemetry_service.record_metric('memory_usage', memory_usage)
        current_app.telemetry_service.record_metric('active_sessions', sessions_stats['total_sessions'])
        
        health = {
            'status': 'healthy' if cpu_usage < 90 and memory_usage < 90 else 'degraded',
            'uptime': time.time() - current_app.telemetry_service.start_time,
            'metrics': {
                'cpu_usage': round(cpu_usage, 2),
                'memory_usage': round(memory_usage, 2),
                'active_sessions': sessions_stats['total_sessions'],
                'cache_hit_rate': cache_stats['hit_rate'],
                'total_inferences': len(current_app.telemetry_service.logs) - 1
            },
            'model': {
                'status': model_status['status'],
                'current_model': model_status['current_model']['name'] if model_status['current_model'] else None
            }
        }
        
        return jsonify(health), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('HEALTH', str(e))
        return jsonify({'status': 'error', 'message': str(e)}), 500
