"""Telemetry Service - Logging and monitoring"""
import time
from datetime import datetime
import json

class TelemetryService:
    def __init__(self, max_logs=1000):
        self.logs = []
        self.metrics = []
        self.max_logs = max_logs
        self.start_time = time.time()
    
    def log(self, level, component, message, metadata=None):
        """Log an event"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'level': level,
            'component': component,
            'message': message,
            'metadata': metadata or {},
            'uptime': time.time() - self.start_time
        }
        
        self.logs.append(log_entry)
        
        # Keep logs under max size
        if len(self.logs) > self.max_logs:
            self.logs.pop(0)
        
        # Print to console in development
        print(f"[{level}][{component}] {message}", metadata or "")
        
        return log_entry
    
    def log_inference_request(self, session_id, messages_count, response_length, latency, is_cached):
        """Log inference request"""
        return self.log('INFO', 'INFERENCE', 'Inference request processed', {
            'session_id': session_id,
            'messages_count': messages_count,
            'response_length': response_length,
            'latency': latency,
            'is_cached': is_cached,
            'tokens_per_second': (response_length / (latency / 1000)) if not is_cached else 0
        })
    
    def log_api_request(self, method, endpoint, status_code, latency):
        """Log API request"""
        return self.log('INFO', 'API', f'{method} {endpoint}', {
            'status_code': status_code,
            'latency': latency
        })
    
    def log_admin_action(self, admin, action, target, changes=None):
        """Log admin action"""
        return self.log('INFO', 'ADMIN', f'Admin action: {action}', {
            'admin': admin,
            'action': action,
            'target': target,
            'changes': changes or {}
        })
    
    def log_error(self, component, error_message, context=None):
        """Log error"""
        return self.log('ERROR', component, error_message, context or {})
    
    def record_metric(self, name, value, tags=None):
        """Record a metric"""
        metric = {
            'timestamp': datetime.now().isoformat(),
            'name': name,
            'value': value,
            'tags': tags or {}
        }
        self.metrics.append(metric)
        return metric
    
    def get_logs(self, level=None, component=None, limit=None):
        """Get filtered logs"""
        filtered = self.logs
        
        if level:
            filtered = [l for l in filtered if l['level'] == level]
        if component:
            filtered = [l for l in filtered if l['component'] == component]
        if limit:
            filtered = filtered[-limit:]
        
        return filtered
    
    def get_logs_as_text(self, limit=100):
        """Get logs as formatted text"""
        filtered_logs = self.logs[-limit:] if limit else self.logs
        lines = []
        for log in filtered_logs:
            time_str = log['timestamp'].split('T')[1][:8]
            lines.append(f"[{time_str}] [{log['level']}] {log['component']}: {log['message']}")
        return '\n'.join(lines)
    
    def get_health_status(self):
        """Get system health based on metrics"""
        return {
            'status': 'healthy',
            'uptime': time.time() - self.start_time,
            'total_logs': len(self.logs),
            'total_metrics': len(self.metrics)
        }
    
    def generate_report(self):
        """Generate telemetry report"""
        uptime = time.time() - self.start_time
        inference_logs = [l for l in self.logs if l['component'] == 'INFERENCE']
        error_logs = [l for l in self.logs if l['level'] == 'ERROR']
        
        avg_latency = 0
        if inference_logs:
            latencies = [l['metadata'].get('latency', 0) for l in inference_logs]
            avg_latency = sum(latencies) / len(latencies)
        
        return {
            'uptime_seconds': uptime,
            'uptime_minutes': round(uptime / 60, 2),
            'total_logs': len(self.logs),
            'total_metrics': len(self.metrics),
            'total_inferences': len(inference_logs),
            'total_errors': len(error_logs),
            'average_latency_ms': round(avg_latency, 2),
            'recent_errors': error_logs[-5:] if error_logs else []
        }
    
    def clear_logs(self):
        """Clear all logs"""
        count = len(self.logs)
        self.logs = []
        return count
    
    def clear_metrics(self):
        """Clear all metrics"""
        count = len(self.metrics)
        self.metrics = []
        return count
