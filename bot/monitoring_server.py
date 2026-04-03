"""
Monitoring endpoints for Pull Request Bot
Provides HTTP endpoints for metrics and health monitoring
"""

import json
import os
from datetime import datetime
from typing import Dict, Any
from flask import Flask, jsonify, request

from bot.monitoring import get_metrics_collector, get_health_checker


def create_monitoring_app() -> Flask:
    """Create Flask app for monitoring endpoints"""
    app = Flask(__name__)
    
    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        try:
            health_checker = get_health_checker()
            health_status = health_checker.check_health()
            return jsonify(health_status), 200
        except Exception as e:
            return jsonify({
                "status": "error",
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e)
            }), 500
    
    @app.route('/metrics', methods=['GET'])
    def get_metrics():
        """Get performance metrics"""
        try:
            metrics_collector = get_metrics_collector()
            
            # Get query parameters
            summary_only = request.args.get('summary', 'false').lower() == 'true'
            recent_count = int(request.args.get('recent', 10))
            
            if summary_only:
                data = {
                    "performance_summary": metrics_collector.get_performance_summary(),
                    "system_summary": metrics_collector.get_system_summary(),
                    "timestamp": datetime.utcnow().isoformat()
                }
            else:
                data = {
                    "performance_summary": metrics_collector.get_performance_summary(),
                    "system_summary": metrics_collector.get_system_summary(),
                    "recent_bot_metrics": [
                        {
                            "timestamp": m.timestamp.isoformat(),
                            "pr_number": m.pr_number,
                            "execution_time": m.execution_time,
                            "quality_score": m.quality_score,
                            "files_processed": m.files_processed,
                            "api_calls_made": m.api_calls_made,
                            "cache_hits": m.cache_hits,
                            "cache_misses": m.cache_misses,
                            "errors": m.errors,
                            "warnings": m.warnings,
                            "reviewers_suggested": m.reviewers_suggested,
                            "labels_suggested": m.labels_suggested,
                            "comments_analyzed": m.comments_analyzed
                        }
                        for m in metrics_collector.get_recent_bot_metrics(recent_count)
                    ],
                    "recent_system_metrics": [
                        {
                            "timestamp": m.timestamp.isoformat(),
                            "memory_usage_mb": m.memory_usage_mb,
                            "cpu_usage_percent": m.cpu_usage_percent,
                            "disk_usage_percent": m.disk_usage_percent,
                            "active_threads": m.active_threads,
                            "cache_size": m.cache_size,
                            "models_loaded": m.models_loaded
                        }
                        for m in metrics_collector.get_recent_system_metrics(recent_count)
                    ],
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            return jsonify(data), 200
            
        except Exception as e:
            return jsonify({
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }), 500
    
    @app.route('/metrics/export', methods=['POST'])
    def export_metrics():
        """Export metrics to file"""
        try:
            metrics_collector = get_metrics_collector()
            
            # Get export parameters
            data = request.get_json() or {}
            filepath = data.get('filepath')
            
            if not filepath:
                # Generate default filepath
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                metrics_dir = os.getenv("METRICS_DIR", "metrics")
                os.makedirs(metrics_dir, exist_ok=True)
                filepath = os.path.join(metrics_dir, f"metrics_{timestamp}.json")
            
            success = metrics_collector.export_metrics(filepath)
            
            if success:
                return jsonify({
                    "success": True,
                    "filepath": filepath,
                    "timestamp": datetime.utcnow().isoformat()
                }), 200
            else:
                return jsonify({
                    "success": False,
                    "error": "Failed to export metrics",
                    "timestamp": datetime.utcnow().isoformat()
                }), 500
                
        except Exception as e:
            return jsonify({
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }), 500
    
    @app.route('/status', methods=['GET'])
    def get_status():
        """Get overall bot status"""
        try:
            metrics_collector = get_metrics_collector()
            health_checker = get_health_checker()
            
            # Get summaries
            perf_summary = metrics_collector.get_performance_summary()
            system_summary = metrics_collector.get_system_summary()
            health_status = health_checker.check_health()
            
            status = {
                "status": health_status["status"],
                "timestamp": datetime.utcnow().isoformat(),
                "performance": perf_summary,
                "system": system_summary,
                "health_checks": health_status["checks"]
            }
            
            return jsonify(status), 200
            
        except Exception as e:
            return jsonify({
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }), 500
    
    return app


def run_monitoring_server(host: str = "0.0.0.0", port: int = 8080, debug: bool = False) -> None:
    """Run the monitoring server"""
    app = create_monitoring_app()
    app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Run Pull Request Bot monitoring server')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=8080, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    print(f"Starting monitoring server on {args.host}:{args.port}")
    run_monitoring_server(host=args.host, port=args.port, debug=args.debug)
