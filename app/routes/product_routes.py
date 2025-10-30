from fastapi import APIRouter, Depends, status, Path
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from app.database.connection import get_db
from app.models.user import User
from app.schemas.user_schemas import UserCreate, UserUpdate, UserResponse
from app.auth import hash_password, get_current_user
from app.exceptions import (
    handle_route_exceptions,
    safe_db_execute,
    safe_db_commit,
    check_resource_exists,
    check_resource_ownership,
    check_unique_constraint,
    ConflictError,
    AuthorizationError,
    ValidationError
)
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/user", tags=["users"])

@router.post("", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
@handle_route_exceptions
async def create_user(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Create a new user account"""
    
    # Check if user already exists
    existing_user = await safe_db_execute(
        db,
        db.execute,
        select(User).where(User.email == user_data.username)
    )
    await check_unique_constraint(existing_user.scalar_one_or_none(), "email", "User")
    
    # Hash the password
    hashed_password = hash_password(user_data.password)
    
    # Create new user
    db_user = User(
        email=user_data.username,
        password=hashed_password,
        first_name=user_data.first_name,
        last_name=user_data.last_name
    )
    
    db.add(db_user)
    
    try:
        await safe_db_commit(db)
        await db.refresh(db_user)
    except Exception as e:
        # Handle IntegrityError specifically for unique constraint
        if "duplicate key" in str(e).lower() or isinstance(e.__cause__, IntegrityError):
            raise ConflictError("User with this email already exists")
        raise
    
    logger.info(
        f"User created successfully: {db_user.id}",
        extra={'extra_fields': {
            'event': 'user_created',
            'user_id': db_user.id,
            'email': db_user.email
        }}
    )
    
    # Return response
    return UserResponse(
        id=db_user.id,
        username=db_user.email,
        first_name=db_user.first_name,
        last_name=db_user.last_name,
        account_created=db_user.account_created,
        account_updated=db_user.account_updated
    )

@router.get("/{userId}", response_model=UserResponse)
@handle_route_exceptions
async def get_user_info(
    userId: int = Path(..., gt=0, description="User ID must be a positive integer"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user account information"""
    
    # Check authorization - users can only access their own information
    await check_resource_ownership(userId, current_user.id, "user information")
    
    return UserResponse(
        id=current_user.id,
        username=current_user.email,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        account_created=current_user.account_created,
        account_updated=current_user.account_updated
    )

@router.put("/{userId}", status_code=status.HTTP_204_NO_CONTENT)
@handle_route_exceptions
async def update_user_info(
    userId: int,
    user_update: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user's account information"""
    
    # Check authorization
    await check_resource_ownership(userId, current_user.id, "user information")
    
    if user_update.username is not None and user_update.username != current_user.email:
        raise ValidationError("Username cannot be changed")
    
    # Update all fields
    current_user.first_name = user_update.first_name
    current_user.last_name = user_update.last_name
    current_user.password = hash_password(user_update.password)
    current_user.account_updated = datetime.now(timezone.utc)
    
    await safe_db_commit(db)
    
    logger.info(
        f"User updated successfully: {userId}",
        extra={'extra_fields': {
            'event': 'user_updated',
            'user_id': userId
        }}
    )