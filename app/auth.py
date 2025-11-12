from fastapi import Depends, HTTPException, status
from fastapi import Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError, OperationalError
import bcrypt
from app.database.connection import get_db
from app.models.user import User
import logging

logger = logging.getLogger(__name__)
security = HTTPBasic()

def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

async def get_current_user(
    credentials: HTTPBasicCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Authenticate user with HTTP Basic Auth and verify email.
    Returns User object if authentication successful AND email verified.
    Raises HTTPException(401) if authentication fails.
    Raises HTTPException(403) if email not verified.
    Raises HTTPException(503) if database unavailable.
    """
    try:
        # Query user from database
        result = await db.execute(
            select(User).where(User.email == credentials.username)
        )
        user = result.scalar_one_or_none()
        
        # Check if user exists and password is correct
        if user is None or not verify_password(credentials.password, user.password):
            logger.warning(
                f"Authentication failed for user: {credentials.username}",
                extra={'extra_fields': {
                    'event': 'authentication_failed',
                    'username': credentials.username,
                    'status_code': 401
                }}
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
                headers={"WWW-Authenticate": "Basic"},
            )
        
        # ⭐ NEW: Check email verification status
        if user.email_verified != 'true':
            logger.warning(
                f"Unverified user attempted access: {user.email}",
                extra={'extra_fields': {
                    'event': 'unverified_user_access_attempt',
                    'user_id': user.id,
                    'email': user.email,
                    'status_code': 403
                }}
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email verification required. Please verify your email address to access this resource.",
                headers={"WWW-Authenticate": "Basic"},
            )
        
        # User is authenticated AND verified
        logger.info(
            f"User authenticated and verified successfully: {user.id}",
            extra={'extra_fields': {
                'event': 'user_authenticated',
                'user_id': user.id,
                'email': user.email,
                'email_verified': user.email_verified
            }}
        )
        
        return user
        
    except HTTPException:
        raise
        
    except (SQLAlchemyError, OperationalError, Exception) as e:
        # Log all database errors as 503
        logger.error(
            f"Database error during authentication: {str(e)}",
            extra={'extra_fields': {
                'event': 'auth_database_error',
                'username': credentials.username,
                'status_code': 503,
                'error_type': type(e).__name__
            }},
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service temporarily unavailable"
        )