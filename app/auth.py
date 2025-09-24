import bcrypt
from typing import Optional
from fastapi import Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.database.connection import get_db
from app.exceptions import (
    handle_database_exceptions, 
    DatabaseConnectionError,
    AuthenticationError
)

security = HTTPBasic()

def hash_password(password: str) -> str:
    """Hash a password using BCrypt with salt"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

@handle_database_exceptions
async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    """Get user by email with proper exception handling"""
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()

@handle_database_exceptions
async def authenticate_user(db: AsyncSession, email: str, password: str) -> Optional[User]:
    """Authenticate user with email and password"""
    user = await get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.password):
        return None
    return user

async def get_current_user(
    credentials: HTTPBasicCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current authenticated user with proper exception prioritization.
    Database connection errors take priority over authentication errors.
    """
    try:
        user = await authenticate_user(db, credentials.username, credentials.password)
        if not user:
            raise AuthenticationError("Invalid authentication credentials")
        return user
    except DatabaseConnectionError:
    
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service temporarily unavailable"
        )
    except AuthenticationError: 
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Basic"}
        )
    except Exception as e:

        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service temporarily unavailable"
        )