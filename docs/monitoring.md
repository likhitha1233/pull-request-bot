# Pull Request Bot Monitoring

The Pull Request Bot includes comprehensive monitoring and metrics collection capabilities for production observability.

## Monitoring Features

### Metrics Collection
- **Performance Metrics**: Execution time, quality scores, files processed
- **API Metrics**: GitHub API calls, rate limiting, cache performance
- **System Metrics**: Memory usage, CPU usage, disk usage, thread count
- **Error Tracking**: Error counts, warning counts, failure rates
- **Model Metrics**: Model loading status, resource usage

### Health Checks
- **System Health**: Memory, CPU, disk space monitoring
- **Performance Health**: Error rates, execution time thresholds
- **Model Health**: ML model availability and loading status
- **Configuration Health**: Valid settings and environment checks

## Configuration

### Environment Variables
```bash
# Enable metrics export
EXPORT_METRICS=true

# Metrics export directory
METRICS_DIR=metrics

# Log level for monitoring
LOG_LEVEL=INFO
```

### Monitoring Endpoints

When running the monitoring server, the following endpoints are available:

#### Health Check
```
GET /health
```
Returns overall health status with detailed checks.

#### Metrics
```
GET /metrics?summary=true&recent=10
```
- `summary=true`: Return only summary statistics
- `recent=10`: Number of recent metrics to include

#### Status
```
GET /status
```
Returns combined status with performance, system, and health data.

#### Export Metrics
```
POST /metrics/export
{
  "filepath": "/path/to/metrics.json"
}
```
Exports current metrics to JSON file.

## Usage

### Built-in Monitoring
The bot automatically collects metrics during execution. No additional setup required.

### Monitoring Server
Run the standalone monitoring server:

```bash
python -m bot.monitoring_server --host 0.0.0.0 --port 8080
```

### Metrics Export
Enable automatic metrics export:

```bash
export EXPORT_METRICS=true
export METRICS_DIR=./metrics
python bot/reviewer.py
```

## Metrics Data Structure

### Bot Metrics
```json
{
  "timestamp": "2024-01-01T12:00:00Z",
  "pr_number": 123,
  "execution_time": 15.5,
  "quality_score": 85.2,
  "files_processed": 5,
  "api_calls_made": 12,
  "cache_hits": 8,
  "cache_misses": 4,
  "errors": [],
  "warnings": ["Unsupported file type: image.jpg"],
  "reviewers_suggested": 2,
  "labels_suggested": 3,
  "comments_analyzed": 5
}
```

### System Metrics
```json
{
  "timestamp": "2024-01-01T12:00:00Z",
  "memory_usage_mb": 512.5,
  "cpu_usage_percent": 25.3,
  "disk_usage_percent": 45.2,
  "active_threads": 8,
  "cache_size": 156,
  "models_loaded": 3
}
```

### Health Status
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "checks": {
    "memory": {
      "status": "healthy",
      "message": "Memory usage: 512.5MB"
    },
    "cpu": {
      "status": "healthy", 
      "message": "CPU usage: 25.3%"
    },
    "models": {
      "status": "healthy",
      "message": "All 3 models loaded"
    }
  }
}
```

## Alerting Thresholds

### System Thresholds
- **Memory**: Warning at 1GB, Critical at 2GB
- **CPU**: Warning at 80%, Critical at 95%
- **Disk**: Warning at 90%, Critical at 95%

### Performance Thresholds
- **Error Rate**: Warning at 5%, Critical at 10%
- **Execution Time**: Warning at 60 seconds
- **Cache Hit Rate**: Warning below 70%

## Integration with Monitoring Systems

### Prometheus
The metrics can be exported in JSON format for Prometheus integration:

```bash
curl http://localhost:8080/metrics/summary
```

### Grafana
Use the monitoring server endpoints as data sources for Grafana dashboards.

### Kubernetes
Health checks can be used for Kubernetes liveness and readiness probes:

```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8080
  initialDelaySeconds: 30
  periodSeconds: 10
```

## Performance Impact

- **Low Overhead**: Monitoring adds minimal performance impact (< 5%)
- **Background Collection**: System metrics collected in separate thread
- **Configurable**: Can be disabled or customized as needed
- **Memory Efficient**: Metrics history limited to prevent memory leaks

## Troubleshooting

### Common Issues
1. **Missing psutil**: Install with `pip install psutil`
2. **Permission Denied**: Check file permissions for metrics directory
3. **High Memory**: Reduce metrics history size
4. **Missing Models**: Check model loading status in health checks

### Debug Mode
Enable debug logging for troubleshooting:

```bash
export LOG_LEVEL=DEBUG
python -m bot.monitoring_server --debug
```

This comprehensive monitoring system provides full observability for the Pull Request Bot in production environments.
