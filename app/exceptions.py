from fastapi import HTTPException, status
from fastapi.responses import Response
from sqlalchemy.exc import SQLAlchemyError, OperationalError, IntegrityError
import asyncpg
import logging
from typing import Optional, Any, Callable
from functools import wraps
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession


import time
from app.services.metrics_service import metrics_service

# Configure logging
logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger(__name__)

# Custom exception classes
class DatabaseConnectionError(Exception):
    """Raised when database connection fails"""
    pass

class AuthenticationError(Exception):
    """Raised when authentication fails"""
    pass

class AuthorizationError(Exception):
    """Raised when user lacks permissions"""
    pass

class ValidationError(Exception):
    """Raised when data validation fails"""
    pass

class NotFoundError(Exception):
    """Raised when resource is not found"""
    pass

class ConflictError(Exception):
    """Raised when resource conflicts (duplicate keys, etc.)"""
    pass

# Exception handler functions
def handle_database_exceptions(func):
    """Decorator to handle database-related exceptions"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except (SQLAlchemyError, OperationalError, asyncpg.PostgresError, ConnectionError) as e:
            logger.error(f"Database error in {func.__name__}: {str(e)}")
            # Try to rollback if db session is available
            for arg in args + tuple(kwargs.values()):
                if hasattr(arg, 'rollback'):
                    try:
                        await arg.rollback()
                    except Exception:
                        pass
                    break
            raise DatabaseConnectionError("Database connection failed")
        except Exception as e:
            # Log unexpected errors but don't expose them
            logger.error(f"Unexpected error in {func.__name__}: {str(e)}")
            # Check if it might be a database-related error
            error_str = str(e).lower()
            if any(keyword in error_str for keyword in ['connection', 'database', 'postgresql', 'asyncpg']):
                raise DatabaseConnectionError("Database connection failed")
            raise e
    return wrapper

def handle_route_exceptions(func):
    """Decorator to handle all route exceptions and return appropriate responses"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except DatabaseConnectionError:
            return Response(content="", status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AuthenticationError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e) if str(e) else "Invalid authentication credentials",
                headers={"WWW-Authenticate": "Basic"}
            )
        except AuthorizationError as e:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=str(e) if str(e) else "Insufficient permissions"
            )
        except NotFoundError as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e) if str(e) else "Resource not found"
            )
        except ConflictError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e) if str(e) else "Resource conflict"
            )
        except ValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e) if str(e) else "Validation error"
            )
        except HTTPException:
            # Re-raise existing HTTP exceptions
            raise
        except Exception as e:
            logger.error(f"Unexpected error in route {func.__name__}: {str(e)}")
            return Response(content="", status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    return wrapper

# Database operation helpers
async def safe_db_execute(db_session, operation: Callable, *args, **kwargs):
    """Safely execute database operations with proper error handling"""
    try:
        result = await operation(*args, **kwargs)
        return result
    except (SQLAlchemyError, OperationalError, asyncpg.PostgresError, ConnectionError) as e:
        logger.error(f"Database operation failed: {str(e)}")
        try:
            await db_session.rollback()
        except Exception:
            pass
        raise DatabaseConnectionError("Database connection failed")
    except Exception as e:
        logger.error(f"Unexpected error in database operation: {str(e)}")
        try:
            await db_session.rollback()
        except Exception:
            pass
        # Check if it's a database-related error
        error_str = str(e).lower()
        if any(keyword in error_str for keyword in ['connection', 'database', 'postgresql', 'asyncpg']):
            raise DatabaseConnectionError("Database connection failed")
        raise e

async def safe_db_commit(db_session):
    """Safely commit database changes"""
    try:
        await db_session.commit()
    except (SQLAlchemyError, OperationalError, asyncpg.PostgresError, ConnectionError) as e:
        logger.error(f"Database commit failed: {str(e)}")
        try:
            await db_session.rollback()
        except Exception:
            pass
        raise DatabaseConnectionError("Database connection failed")
    except Exception as e:
        logger.error(f"Unexpected error during commit: {str(e)}")
        try:
            await db_session.rollback()
        except Exception:
            pass
        error_str = str(e).lower()
        if any(keyword in error_str for keyword in ['connection', 'database', 'postgresql', 'asyncpg']):
            raise DatabaseConnectionError("Database connection failed")
        raise e

# Health check specific headers
COMMON_HEADERS = {
    "Cache-Control": "no-cache,no-store,must-revalidate",
    "Pragma": "no-cache", 
    "X-Content-Type-Options": "nosniff"
}

def handle_health_check_exceptions(func):
    """Special exception handler for health check endpoint"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except DatabaseConnectionError:
            return Response(content="", status_code=503, headers=COMMON_HEADERS)
        except Exception as e:
            logger.error(f"Unexpected error in health check: {str(e)}")
            return Response(content="", status_code=503, headers=COMMON_HEADERS)
    return wrapper

# Utility functions for common checks
async def check_resource_ownership(resource_owner_id: int, current_user_id: int, resource_type: str = "resource"):
    """Check if current user owns the resource"""
    if resource_owner_id != current_user_id:
        raise AuthorizationError(f"You don't have permission to access this {resource_type}")

async def check_resource_exists(resource, resource_type: str = "Resource"):
    """Check if resource exists"""
    if not resource:
        raise NotFoundError(f"{resource_type} not found")

async def check_unique_constraint(existing_resource, field_name: str, resource_type: str = "Resource"):
    """Check for unique constraint violations"""
    if existing_resource:
        raise ConflictError(f"{resource_type} with this {field_name} already exists")
    





# Update your safe_db_execute function:
async def safe_db_execute(db: AsyncSession, db_func, *args, **kwargs):
    """Execute database operation with error handling and metrics"""
    start_time = time.time()
    try:
        result = await db_func(*args, **kwargs)
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing("execute", duration_ms)
        return result
    except (OperationalError, DBAPIError) as e:
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing("execute.error", duration_ms)
        logger.error(f"Database operation failed after {duration_ms:.2f}ms: {str(e)}")
        raise DatabaseError("Database connection failed")
    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing("execute.error", duration_ms)
        logger.error(f"Unexpected database error after {duration_ms:.2f}ms: {str(e)}", exc_info=True)
        raise

async def safe_db_commit(db: AsyncSession):
    """Commit database transaction with error handling and metrics"""
    start_time = time.time()
    try:
        await db.commit()
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing("commit", duration_ms)
    except (OperationalError, DBAPIError) as e:
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing("commit.error", duration_ms)
        await db.rollback()
        logger.error(f"Database commit failed after {duration_ms:.2f}ms: {str(e)}")
        raise DatabaseError("Database transaction failed")
    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000
        metrics_service.record_db_timing("commit.error", duration_ms)
        await db.rollback()
        logger.error(f"Unexpected commit error after {duration_ms:.2f}ms: {str(e)}", exc_info=True)
        raise