"""Admin routes"""
from flask import Blueprint, request, jsonify, current_app
import psutil

bp = Blueprint('admin', __name__, url_prefix='/api/v1/admin')

@bp.route('/metrics', methods=['GET'])
def get_metrics():
    """Get system metrics"""
    try:
        cpu_usage = psutil.cpu_percent(interval=0.1)
        memory_info = psutil.virtual_memory()
        memory_usage = memory_info.percent
        
        sessions_stats = current_app.session_manager.get_stats()
        cache_stats = current_app.cache_manager.get_stats()
        
        metrics = {
            'cpu_usage': round(cpu_usage, 2),
            'memory_usage': round(memory_usage, 2),
            'active_sessions': sessions_stats['total_sessions'],
            'total_messages': sessions_stats['total_messages'],
            'cache_hit_rate': cache_stats['hit_rate'],
            'cache_entries': cache_stats['entries'],
            'cache_utilization': cache_stats['utilization_percent']
        }
        
        return jsonify(metrics), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to get metrics'}), 500

@bp.route('/cache/config', methods=['POST'])
def update_cache_config():
    """Update cache configuration"""
    try:
        data = request.get_json()
        ttl = data.get('ttl')
        max_size = data.get('maxSize')
        
        if ttl:
            current_app.cache_manager.set_ttl(ttl)
        if max_size:
            current_app.cache_manager.set_max_size(max_size)
        
        current_app.telemetry_service.log_admin_action(
            'admin', 'UPDATE_CACHE_CONFIG', 'cache',
            {'ttl': ttl, 'max_size': max_size}
        )
        
        return jsonify({'success': True, 'message': 'Cache configuration updated'}), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to update cache config'}), 500

@bp.route('/cache/stats', methods=['GET'])
def get_cache_stats():
    """Get cache statistics"""
    try:
        stats = current_app.cache_manager.get_stats()
        return jsonify(stats), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to get cache stats'}), 500

@bp.route('/cache/clear', methods=['POST'])
def clear_cache():
    """Clear all cache"""
    try:
        entries_removed = current_app.cache_manager.clear()
        
        current_app.telemetry_service.log_admin_action(
            'admin', 'CLEAR_CACHE', 'cache',
            {'entries_removed': entries_removed}
        )
        
        return jsonify({
            'success': True,
            'message': 'Cache cleared',
            'entriesRemoved': entries_removed
        }), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to clear cache'}), 500

@bp.route('/model/status', methods=['GET'])
def get_model_status():
    """Get model status"""
    try:
        status = current_app.model_manager.get_status()
        return jsonify(status), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to get model status'}), 500

@bp.route('/model/reload', methods=['POST'])
def reload_model():
    """Reload model"""
    try:
        data = request.get_json()
        model_id = data.get('modelName', 'tinyllama-1.1b')
        
        result = current_app.model_manager.load_model(model_id)
        
        current_app.telemetry_service.log_admin_action(
            'admin', 'RELOAD_MODEL', f'model:{model_id}',
            {'model_id': model_id}
        )
        
        return jsonify(result), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to reload model', 'message': str(e)}), 500

@bp.route('/logs', methods=['GET'])
def get_logs():
    """Get system logs"""
    try:
        limit = request.args.get('limit', 100, type=int)
        logs = current_app.telemetry_service.get_logs(limit=limit)
        
        return jsonify({'logs': logs}), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to get logs'}), 500

@bp.route('/report', methods=['GET'])
def get_report():
    """Get telemetry report"""
    try:
        report = current_app.telemetry_service.generate_report()
        return jsonify(report), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to generate report'}), 500

@bp.route('/health', methods=['GET'])
def get_health():
    """Get system health"""
    try:
        health = current_app.telemetry_service.get_health_status()
        return jsonify(health), 200
    
    except Exception as e:
        current_app.telemetry_service.log_error('ADMIN', str(e))
        return jsonify({'error': 'Failed to get health status'}), 500
