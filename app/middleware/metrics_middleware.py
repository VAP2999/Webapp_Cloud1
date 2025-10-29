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
        logger.info(f"Incoming request: {method} {path} from {client_host}")
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate duration in milliseconds
            duration_ms = (time.time() - start_time) * 1000
            
            # Create log message
            log_message = (
                f"Request completed: {method} {path} - "
                f"Status: {response.status_code} - "
                f"Duration: {duration_ms:.2f}ms"
            )
            
            # Log with appropriate level based on status code
            if response.status_code >= 500:
                logger.error(log_message)
            elif response.status_code >= 400:
                logger.warning(log_message)
            else:
                logger.info(log_message)
            
            # Send metrics (count and timing)
            metrics_service.increment_api_call(path, method)
            metrics_service.record_api_timing(path, method, duration_ms)
            
            return response
            
        except Exception as e:
            # Calculate duration even on error
            duration_ms = (time.time() - start_time) * 1000
            
            # Log error with full stack trace
            logger.error(
                f"Request failed: {method} {path} - "
                f"Error: {str(e)} - "
                f"Duration: {duration_ms:.2f}ms",
                exc_info=True  # This includes the stack trace
            )
            
            # Still send metrics for failed requests
            metrics_service.increment_api_call(path, method)
            metrics_service.record_api_timing(path, method, duration_ms)
            
            # Re-raise the exception to let FastAPI handle it
            raise