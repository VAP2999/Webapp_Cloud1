import statsd
import time
import functools
from typing import Callable, Any
from app.config import STATSD_HOST, STATSD_PORT, STATSD_PREFIX
import logging

logger = logging.getLogger(__name__)

class MetricsService:
    """Service for collecting and sending custom metrics to CloudWatch via StatsD"""
    
    def __init__(self):
        try:
            self.client = statsd.StatsClient(
                host=STATSD_HOST,
                port=STATSD_PORT,
                prefix=STATSD_PREFIX
            )
            self.enabled = True
            logger.info(f"StatsD client initialized: {STATSD_HOST}:{STATSD_PORT}")
        except Exception as e:
            logger.warning(f"Failed to initialize StatsD client: {e}. Metrics disabled.")
            self.client = None
            self.enabled = False
    
    def increment_api_call(self, endpoint: str, method: str):
        """Increment API call counter"""
        if not self.enabled:
            return
        
        try:
            metric_name = f"api.{method.lower()}.{endpoint.replace('/', '.').strip('.')}.count"
            self.client.incr(metric_name)
        except Exception as e:
            logger.error(f"Failed to send API count metric: {e}")
    
    def record_api_timing(self, endpoint: str, method: str, duration_ms: float):
        """Record API call duration"""
        if not self.enabled:
            return
        
        try:
            metric_name = f"api.{method.lower()}.{endpoint.replace('/', '.').strip('.')}.timing"
            self.client.timing(metric_name, duration_ms)
        except Exception as e:
            logger.error(f"Failed to send API timing metric: {e}")
    
    def record_db_timing(self, operation: str, duration_ms: float):
        """Record database query duration"""
        if not self.enabled:
            return
        
        try:
            metric_name = f"database.{operation}.timing"
            self.client.timing(metric_name, duration_ms)
        except Exception as e:
            logger.error(f"Failed to send DB timing metric: {e}")
    
    def record_s3_timing(self, operation: str, duration_ms: float):
        """Record S3 operation duration"""
        if not self.enabled:
            return
        
        try:
            metric_name = f"s3.{operation}.timing"
            self.client.timing(metric_name, duration_ms)
        except Exception as e:
            logger.error(f"Failed to send S3 timing metric: {e}")

# Global metrics instance
metrics_service = MetricsService()