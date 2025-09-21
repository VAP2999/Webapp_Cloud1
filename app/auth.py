import bcrypt
from typing import Optional
from fastapi import HTTPException,Depends,status
from fastapi.security import HTTPBasic,HTTPBasicCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.database.connection import get_db

security=HTTPBasic()

def hash_password(password: str) -> str:
    """Hash a password using BCrypt with salt"""
    # Generate salt and hash password
    salt=bcrypt.gensalt()
    hashed=bcrypt.hashpw(password.encode('utf-8'),salt)
    return hashed.decode('utf-8')

def verify_password(plain_password:str,hashed_password:str)->bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(plain_password.encode('utf-8'),hashed_password.encode('utf-8'))

async def get_user_by_email(db:AsyncSession,email:str)->Optional[User]:
    """Get user by email"""
    result=await db.execute(select(User).where(User.email==email))
    return result.scalar_one_or_none()

async def authenticate_user(db:AsyncSession,email:str,password:str)->Optional[User]:
    """Authenticate user with email and password"""
    user=await get_user_by_email(db,email)
    if not user:
        return None
    if not verify_password(password,user.password):
        return None
    return user

async def get_current_user(
    credentials: HTTPBasicCredentials=Depends(security),
    db: AsyncSession=Depends(get_db)
) -> User:
    """Get current authenticated user"""
    user = await authenticate_user(db,credentials.username,credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return user