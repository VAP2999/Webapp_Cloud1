import logging
from typing import Any, Dict, Optional
from fastapi import HTTPException, status
from functools import wraps
import time

logger = logging.getLogger(__name__)

class AppException(HTTPException):
    """Base exception class with structured logging"""
    
    def __init__(
        self, 
        status_code: int, 
        detail: str,
        event: str,
        endpoint: Optional[str] = None,
        extra_data: Optional[Dict[str, Any]] = None
    ):
        super().__init__(status_code=status_code, detail=detail)
        self.event = event
        self.endpoint = endpoint
        self.extra_data = extra_data or {}


class NotFoundError(AppException):
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=detail,
            event="resource_not_found"
        )
        logger.warning(
            f"Resource not found: {detail}",
            extra={'extra_fields': {
                'event': 'resource_not_found',
                'status_code': 404,
                'detail': detail
            }}
        )


class AuthorizationError(AppException):
    def __init__(self, detail: str = "Unauthorized access"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            event="authorization_error"
        )
        logger.warning(
            f"Authorization failed: {detail}",
            extra={'extra_fields': {
                'event': 'authorization_error',
                'status_code': 403,
                'detail': detail
            }}
        )


class ValidationError(AppException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            event="validation_error"
        )
        logger.warning(
            f"Validation error: {detail}",
            extra={'extra_fields': {
                'event': 'validation_error',
                'status_code': 400,
                'detail': detail
            }}
        )


class ConflictError(AppException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            event="conflict_error"
        )
        logger.warning(
            f"Conflict error: {detail}",
            extra={'extra_fields': {
                'event': 'conflict_error',
                'status_code': 400,
                'detail': detail
            }}
        )


class ServiceUnavailableError(AppException):
    def __init__(self, detail: str = "Service temporarily unavailable"):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
            event="service_unavailable"
        )
        logger.error(
            f"Service unavailable: {detail}",
            extra={'extra_fields': {
                'event': 'service_unavailable',
                'status_code': 503,
                'detail': detail
            }}
        )


async def check_resource_exists(resource, resource_name: str):
    """Check if resource exists, raise NotFoundError if not"""
    if resource is None:
        raise NotFoundError(f"{resource_name} not found")


async def check_resource_ownership(resource_owner_id: int, current_user_id: int, resource_type: str):
    """Check if user owns the resource, raise AuthorizationError if not"""
    if resource_owner_id != current_user_id:
        raise AuthorizationError(f"You don't have permission to access this {resource_type}")


async def check_unique_constraint(existing_resource, field_name: str, resource_name: str):
    """Check if resource already exists, raise ConflictError if it does"""
    if existing_resource is not None:
        raise ConflictError(f"{resource_name} with this {field_name} already exists")


async def safe_db_execute(db, method, *args, **kwargs):
    """Execute database operation with proper error logging and timing metrics"""
    from app.services.metrics_service import metrics_service
    
    start_time = time.time()
    operation = method.__name__ if hasattr(method, '__name__') else 'query'
    
    try:
        result = await method(*args, **kwargs)
        
        # Record DB timing for successful operations
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing(operation, duration_ms)
        
        return result
        
    except Exception as e:
        # Record timing even on error
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing(f"{operation}.error", duration_ms)
        
        logger.error(
            f"Database operation failed: {operation} after {duration_ms:.2f}ms",
            extra={'extra_fields': {
                'event': 'database_error',
                'operation': operation,
                'status_code': 503,
                'duration_ms': duration_ms,
                'error': str(e)
            }},
            exc_info=True
        )
        raise ServiceUnavailableError("Database connection failed")


async def safe_db_commit(db):
    """Commit database transaction with proper error logging and timing metrics"""
    from app.services.metrics_service import metrics_service
    
    start_time = time.time()
    
    try:
        await db.commit()
        
        # Record commit timing
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing("commit", duration_ms)
        
    except Exception as e:
        await db.rollback()
        
        # Record error timing
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing("commit.error", duration_ms)
        
        logger.error(
            f"Database commit failed after {duration_ms:.2f}ms",
            extra={'extra_fields': {
                'event': 'database_commit_error',
                'status_code': 503,
                'duration_ms': duration_ms,
                'error': str(e)
            }},
            exc_info=True
        )
        raise ServiceUnavailableError("Database connection failed")


def handle_route_exceptions(func):
    """
    Decorator for route handlers that catches and logs exceptions properly
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            result = await func(*args, **kwargs)
            return result
        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                f"Unexpected error in {func.__name__}: {str(e)}",
                extra={'extra_fields': {
                    'event': 'unexpected_error',
                    'endpoint': f"{func.__module__}.{func.__name__}",
                    'status_code': 500,
                    'error': str(e)
                }},
                exc_info=True
            )
            raise HTTPException(
                status_code=500,
                detail="Internal server error"
            )
    
    return wrapper