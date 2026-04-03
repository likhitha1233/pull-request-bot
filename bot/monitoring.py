"""
Monitoring and metrics collection for Pull Request Bot
"""

import time
import json
import os
import threading
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict, field
from collections import defaultdict, deque
import logging

logger = logging.getLogger(__name__)


@dataclass
class BotMetrics:
    """Bot performance metrics"""
    timestamp: datetime
    pr_number: int
    execution_time: float
    quality_score: float
    files_processed: int
    api_calls_made: int
    cache_hits: int
    cache_misses: int
    errors: List[str]
    warnings: List[str]
    reviewers_suggested: int
    labels_suggested: int
    comments_analyzed: int


@dataclass
class SystemMetrics:
    """System resource metrics"""
    timestamp: datetime
    memory_usage_mb: float
    cpu_usage_percent: float
    disk_usage_percent: float
    active_threads: int
    cache_size: int
    models_loaded: int


class MetricsCollector:
    """Collects and manages bot metrics"""
    
    def __init__(self, max_history: int = 1000):
        self.max_history = max_history
        self.bot_metrics: deque = deque(maxlen=max_history)
        self.system_metrics: deque = deque(maxlen=max_history)
        self._lock = threading.Lock()
        
        # Counters
        self.total_prs_processed = 0
        self.total_errors = 0
        self.total_api_calls = 0
        self.total_cache_hits = 0
        self.total_cache_misses = 0
        
        # Start system monitoring thread
        self._monitoring_active = True
        self._monitoring_thread = threading.Thread(target=self._collect_system_metrics, daemon=True)
        self._monitoring_thread.start()
    
    def record_bot_execution(self, pr_number: int, execution_time: float, 
                           quality_score: float, files_processed: int,
                           api_calls: int, cache_hits: int, cache_misses: int,
                           errors: List[str], warnings: List[str],
                           reviewers_suggested: int, labels_suggested: int,
                           comments_analyzed: int) -> None:
        """Record bot execution metrics"""
        with self._lock:
            metrics = BotMetrics(
                timestamp=datetime.now(timezone.utc),
                pr_number=pr_number,
                execution_time=execution_time,
                quality_score=quality_score,
                files_processed=files_processed,
                api_calls_made=api_calls,
                cache_hits=cache_hits,
                cache_misses=cache_misses,
                errors=errors,
                warnings=warnings,
                reviewers_suggested=reviewers_suggested,
                labels_suggested=labels_suggested,
                comments_analyzed=comments_analyzed
            )
            self.bot_metrics.append(metrics)
            
            # Update counters
            self.total_prs_processed += 1
            self.total_errors += len(errors)
            self.total_api_calls += api_calls
            self.total_cache_hits += cache_hits
            self.total_cache_misses += cache_misses
    
    def _collect_system_metrics(self) -> None:
        """Collect system metrics in background thread"""
        while self._monitoring_active:
            try:
                import psutil
                
                # Get system metrics
                memory = psutil.virtual_memory()
                cpu = psutil.cpu_percent()
                disk = psutil.disk_usage('/')
                threads = threading.active_count()
                
                # Get cache size (approximate)
                cache_size = 0
                try:
                    from bot.reviewer import _cache
                    cache_size = len(_cache.cache)
                except ImportError:
                    pass
                
                # Count loaded models
                models_loaded = 0
                try:
                    from bot.code_quality_scorer import CodeQualityScorer
                    from bot.diff_summarizer import DiffSummarizer
                    from bot.description_llm_feedback import LLMFeedbackGenerator
                    
                    if CodeQualityScorer.is_loaded():
                        models_loaded += 1
                    if DiffSummarizer.is_loaded():
                        models_loaded += 1
                    if LLMFeedbackGenerator.is_loaded():
                        models_loaded += 1
                except ImportError:
                    pass
                
                metrics = SystemMetrics(
                    timestamp=datetime.now(timezone.utc),
                    memory_usage_mb=memory.used / 1024 / 1024,
                    cpu_usage_percent=cpu,
                    disk_usage_percent=disk.percent,
                    active_threads=threads,
                    cache_size=cache_size,
                    models_loaded=models_loaded
                )
                
                with self._lock:
                    self.system_metrics.append(metrics)
                
            except Exception as e:
                logger.error(f"Error collecting system metrics: {e}")
            
            # Collect metrics every 30 seconds
            time.sleep(30)
    
    def get_recent_bot_metrics(self, count: int = 10) -> List[BotMetrics]:
        """Get recent bot execution metrics"""
        with self._lock:
            return list(self.bot_metrics)[-count:]
    
    def get_recent_system_metrics(self, count: int = 10) -> List[SystemMetrics]:
        """Get recent system metrics"""
        with self._lock:
            return list(self.system_metrics)[-count:]
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary statistics"""
        with self._lock:
            if not self.bot_metrics:
                return {}
            
            recent_metrics = list(self.bot_metrics)[-100:]  # Last 100 executions
            
            # Calculate statistics
            execution_times = [m.execution_time for m in recent_metrics]
            quality_scores = [m.quality_score for m in recent_metrics]
            file_counts = [m.files_processed for m in recent_metrics]
            api_counts = [m.api_calls_made for m in recent_metrics]
            
            return {
                "total_prs_processed": self.total_prs_processed,
                "total_errors": self.total_errors,
                "total_api_calls": self.total_api_calls,
                "cache_hit_rate": self.total_cache_hits / (self.total_cache_hits + self.total_cache_misses) * 100 if (self.total_cache_hits + self.total_cache_misses) > 0 else 0,
                "avg_execution_time": sum(execution_times) / len(execution_times) if execution_times else 0,
                "avg_quality_score": sum(quality_scores) / len(quality_scores) if quality_scores else 0,
                "avg_files_processed": sum(file_counts) / len(file_counts) if file_counts else 0,
                "avg_api_calls": sum(api_counts) / len(api_counts) if api_counts else 0,
                "last_execution": recent_metrics[-1].timestamp.isoformat() if recent_metrics else None,
                "error_rate": (self.total_errors / self.total_prs_processed * 100) if self.total_prs_processed > 0 else 0
            }
    
    def get_system_summary(self) -> Dict[str, Any]:
        """Get system resource summary"""
        with self._lock:
            if not self.system_metrics:
                return {}
            
            recent_metrics = list(self.system_metrics)[-10:]  # Last 10 measurements
            
            memory_usage = [m.memory_usage_mb for m in recent_metrics]
            cpu_usage = [m.cpu_usage_percent for m in recent_metrics]
            disk_usage = [m.disk_usage_percent for m in recent_metrics]
            thread_counts = [m.active_threads for m in recent_metrics]
            
            latest = recent_metrics[-1] if recent_metrics else None
            
            return {
                "current_memory_mb": latest.memory_usage_mb if latest else 0,
                "current_cpu_percent": latest.cpu_usage_percent if latest else 0,
                "current_disk_percent": latest.disk_usage_percent if latest else 0,
                "current_threads": latest.active_threads if latest else 0,
                "cache_size": latest.cache_size if latest else 0,
                "models_loaded": latest.models_loaded if latest else 0,
                "avg_memory_mb": sum(memory_usage) / len(memory_usage) if memory_usage else 0,
                "avg_cpu_percent": sum(cpu_usage) / len(cpu_usage) if cpu_usage else 0,
                "max_memory_mb": max(memory_usage) if memory_usage else 0,
                "max_cpu_percent": max(cpu_usage) if cpu_usage else 0,
                "last_measurement": latest.timestamp.isoformat() if latest else None
            }
    
    def record_service_operation(self, service_name: str, operation_name: str, success: bool, execution_time: float, error: Optional[str] = None) -> None:
        """Record service operation metrics"""
        with self._lock:
            self.total_api_calls += 1
            if not success:
                self.total_errors += 1
            
            # Create a bot metrics entry for service operations
            service_metric = BotMetrics(
                timestamp=datetime.now(timezone.utc),
                pr_number=0,  # Service operations aren't tied to specific PRs
                execution_time=execution_time,
                quality_score=0.0,
                files_processed=0,
                api_calls_made=1,
                cache_hits=0,
                cache_misses=0,
                errors=[error] if error else [],
                warnings=[],
                reviewers_suggested=0,
                labels_suggested=0,
                comments_analyzed=0
            )
            self.bot_metrics.append(service_metric)
    
    def export_metrics(self, filepath: str) -> bool:
        """Export metrics to JSON file"""
        try:
            with self._lock:
                data = {
                    "export_timestamp": datetime.now(timezone.utc).isoformat(),
                    "performance_summary": self.get_performance_summary(),
                    "system_summary": self.get_system_summary(),
                    "recent_bot_metrics": [asdict(m) for m in list(self.bot_metrics)[-50:]],
                    "recent_system_metrics": [asdict(m) for m in list(self.system_metrics)[-50:]],
                    "counters": {
                        "total_prs_processed": self.total_prs_processed,
                        "total_errors": self.total_errors,
                        "total_api_calls": self.total_api_calls,
                        "total_cache_hits": self.total_cache_hits,
                        "total_cache_misses": self.total_cache_misses
                    }
                }
            
            # Convert datetime objects to strings
            for metric_list in [data["recent_bot_metrics"], data["recent_system_metrics"]]:
                for metric in metric_list:
                    if "timestamp" in metric:
                        metric["timestamp"] = metric["timestamp"].isoformat()
            
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Metrics exported to {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to export metrics: {e}")
            return False
    
    def cleanup(self) -> None:
        """Cleanup monitoring resources"""
        self._monitoring_active = False
        if self._monitoring_thread.is_alive():
            self._monitoring_thread.join(timeout=5)


class HealthChecker:
    """Health check and status reporting"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics = metrics_collector
    
    def check_health(self) -> Dict[str, Any]:
        """Perform comprehensive health check"""
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "checks": {}
        }
        
        # Check system resources
        system_summary = self.metrics.get_system_summary()
        if system_summary:
            # Memory check
            if system_summary.get("current_memory_mb", 0) > 1000:  # 1GB threshold
                health_status["checks"]["memory"] = {
                    "status": "warning",
                    "message": f"High memory usage: {system_summary['current_memory_mb']:.1f}MB"
                }
                health_status["status"] = "degraded"
            else:
                health_status["checks"]["memory"] = {
                    "status": "healthy",
                    "message": f"Memory usage: {system_summary.get('current_memory_mb', 0):.1f}MB"
                }
            
            # CPU check
            if system_summary.get("current_cpu_percent", 0) > 80:
                health_status["checks"]["cpu"] = {
                    "status": "warning",
                    "message": f"High CPU usage: {system_summary['current_cpu_percent']:.1f}%"
                }
                health_status["status"] = "degraded"
            else:
                health_status["checks"]["cpu"] = {
                    "status": "healthy",
                    "message": f"CPU usage: {system_summary.get('current_cpu_percent', 0):.1f}%"
                }
            
            # Disk check
            if system_summary.get("current_disk_percent", 0) > 90:
                health_status["checks"]["disk"] = {
                    "status": "critical",
                    "message": f"Low disk space: {system_summary['current_disk_percent']:.1f}%"
                }
                health_status["status"] = "critical"
            else:
                health_status["checks"]["disk"] = {
                    "status": "healthy",
                    "message": f"Disk usage: {system_summary.get('current_disk_percent', 0):.1f}%"
                }
        
        # Check performance metrics
        perf_summary = self.metrics.get_performance_summary()
        if perf_summary:
            # Error rate check
            error_rate = perf_summary.get("error_rate", 0)
            if error_rate > 10:  # 10% error rate threshold
                health_status["checks"]["errors"] = {
                    "status": "critical",
                    "message": f"High error rate: {error_rate:.1f}%"
                }
                health_status["status"] = "critical"
            elif error_rate > 5:  # 5% error rate threshold
                health_status["checks"]["errors"] = {
                    "status": "warning",
                    "message": f"Elevated error rate: {error_rate:.1f}%"
                }
                health_status["status"] = "degraded"
            else:
                health_status["checks"]["errors"] = {
                    "status": "healthy",
                    "message": f"Error rate: {error_rate:.1f}%"
                }
            
            # Execution time check
            avg_time = perf_summary.get("avg_execution_time", 0)
            if avg_time > 60:  # 60 second threshold
                health_status["checks"]["performance"] = {
                    "status": "warning",
                    "message": f"Slow execution time: {avg_time:.1f}s"
                }
                health_status["status"] = "degraded"
            else:
                health_status["checks"]["performance"] = {
                    "status": "healthy",
                    "message": f"Average execution time: {avg_time:.1f}s"
                }
        
        # Check model availability
        try:
            from bot.code_quality_scorer import CodeQualityScorer
            from bot.diff_summarizer import DiffSummarizer
            from bot.description_llm_feedback import LLMFeedbackGenerator
            
            models_loaded = 0
            total_models = 3
            
            if CodeQualityScorer.is_loaded():
                models_loaded += 1
            if DiffSummarizer.is_loaded():
                models_loaded += 1
            if LLMFeedbackGenerator.is_loaded():
                models_loaded += 1
            
            if models_loaded == total_models:
                health_status["checks"]["models"] = {
                    "status": "healthy",
                    "message": f"All {models_loaded} models loaded"
                }
            elif models_loaded > 0:
                health_status["checks"]["models"] = {
                    "status": "warning",
                    "message": f"Only {models_loaded}/{total_models} models loaded"
                }
                health_status["status"] = "degraded"
            else:
                health_status["checks"]["models"] = {
                    "status": "critical",
                    "message": "No models loaded"
                }
                health_status["status"] = "critical"
                
        except ImportError as e:
            health_status["checks"]["models"] = {
                "status": "error",
                "message": f"Cannot check model status: {e}"
            }
            health_status["status"] = "critical"
        
        return health_status


# Global metrics collector instance
_metrics_collector = None
_health_checker = None


def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector instance"""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector


def get_health_checker() -> HealthChecker:
    """Get the global health checker instance"""
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker(get_metrics_collector())
    return _health_checker


def cleanup_monitoring() -> None:
    """Cleanup monitoring resources"""
    global _metrics_collector, _health_checker
    if _metrics_collector:
        _metrics_collector.cleanup()
        _metrics_collector = None
    _health_checker = None
