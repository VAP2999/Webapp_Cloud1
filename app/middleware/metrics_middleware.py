import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.services.metrics_service import metrics_service

logger = logging.getLogger(__name__)

class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to track API metrics and log all requests"""
    
    async def dispatch(self, request: Request, call_next):
        # Record start time
        start_time = time.time()
        
        # Get endpoint details
        path = request.url.path
        method = request.method
        
        # Log incoming request with client info
        client_host = request.client.host if request.client else "unknown"
        logger.info(
            f"Incoming request: {method} {path} from {client_host}",
            extra={'extra_fields': {
                'event': 'request_received',
                'method': method,
                'path': path,
                'client_host': client_host
            }}
        )
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate duration in milliseconds
            duration_ms = (time.time() - start_time) * 1000
            
            # Only log successful/non-error requests
            if response.status_code < 400:
                logger.info(
                    f"Request completed: {method} {path} - "
                    f"Status: {response.status_code} - "
                    f"Duration: {duration_ms:.2f}ms",
                    extra={'extra_fields': {
                        'event': 'request_completed',
                        'method': method,
                        'path': path,
                        'status_code': response.status_code,
                        'duration_ms': duration_ms
                    }}
                )
            
            # Send metrics (count and timing)
            metrics_service.increment_api_call(path, method)
            metrics_service.record_api_timing(path, method, duration_ms)
            
            return response
            
        except Exception as e:
            # Calculate duration even on error
            duration_ms = (time.time() - start_time) * 1000
            
            # Don't log the full error here - it's already logged by route decorator
            # Just log that request failed and record metrics
            logger.info(
                f"Request failed: {method} {path} - Duration: {duration_ms:.2f}ms",
                extra={'extra_fields': {
                    'event': 'request_failed',
                    'method': method,
                    'path': path,
                    'duration_ms': duration_ms
                }}
            )
            
            # Still send metrics for failed requests
            metrics_service.increment_api_call(path, method)
            metrics_service.record_api_timing(path, method, duration_ms)
            
            # Re-raise the exception to let FastAPI handle it
            raise