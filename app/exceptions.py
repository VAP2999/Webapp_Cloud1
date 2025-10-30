import logging
from typing import Any, Dict, Optional
from fastapi import HTTPException, status
from functools import wraps
import traceback
import sys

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


class AuthorizationError(AppException):
    def __init__(self, detail: str = "Unauthorized access"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            event="authorization_error"
        )


class ValidationError(AppException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            event="validation_error"
        )


class ConflictError(AppException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            event="conflict_error"
        )


class ServiceUnavailableError(AppException):
    def __init__(self, detail: str = "Service temporarily unavailable"):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
            event="service_unavailable"
        )


def log_exception_with_context(
    exc: Exception,
    endpoint: str,
    message: str,
    event: str,
    status_code: int,
    extra_data: Optional[Dict[str, Any]] = None
):
    """
    Log exception with full context and traceback in structured format
    """
    exc_type, exc_value, exc_traceback = sys.exc_info()
    
    log_data = {
        "message": message,
        "event": event,
        "endpoint": endpoint,
        "status_code": status_code,
        "error": str(exc),
        "exception": {
            "type": exc_type.__name__ if exc_type else type(exc).__name__,
            "message": str(exc),
            "traceback": ''.join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        }
    }
    
    if extra_data:
        log_data.update(extra_data)
    
    logger.error(
        message,
        extra={'extra_fields': log_data},
        exc_info=True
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
    """Execute database operation with proper error logging"""
    try:
        return await method(*args, **kwargs)
    except Exception as e:
        log_exception_with_context(
            exc=e,
            endpoint="database_operation",
            message=f"Database operation failed: {method.__name__}",
            event="database_error",
            status_code=503,
            extra_data={"operation": method.__name__}
        )
        raise ServiceUnavailableError("Database connection failed")


async def safe_db_commit(db):
    """Commit database transaction with proper error logging"""
    try:
        await db.commit()
    except Exception as e:
        await db.rollback()
        log_exception_with_context(
            exc=e,
            endpoint="database_commit",
            message="Database commit failed",
            event="database_commit_error",
            status_code=503
        )
        raise ServiceUnavailableError("Database connection failed")


def handle_route_exceptions(func):
    """
    Decorator for route handlers that catches and logs exceptions properly
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Extract endpoint info from function
        endpoint = f"{func.__module__}.{func.__name__}"
        
        try:
            # Log incoming request
            logger.info(
                f"Request received: {func.__name__}",
                extra={'extra_fields': {
                    'event': 'request_start',
                    'endpoint': endpoint
                }}
            )
            
            result = await func(*args, **kwargs)
            
            # Log successful completion
            logger.debug(
                f"Request completed successfully: {func.__name__}",
                extra={'extra_fields': {
                    'event': 'request_success',
                    'endpoint': endpoint
                }}
            )
            
            return result
            
        except AppException as e:
            # Our custom exceptions - log with context
            log_exception_with_context(
                exc=e,
                endpoint=endpoint,
                message=f"{e.event}: {e.detail}",
                event=e.event,
                status_code=e.status_code,
                extra_data=e.extra_data
            )
            raise
            
        except Exception as e:
            # Unexpected exceptions - log with full details
            log_exception_with_context(
                exc=e,
                endpoint=endpoint,
                message=f"Unexpected error in {func.__name__}: {str(e)}",
                event="unexpected_error",
                status_code=500,
                extra_data={"function": func.__name__}
            )
            raise HTTPException(
                status_code=500,
                detail="Internal server error"
            )
    
    return wrapper