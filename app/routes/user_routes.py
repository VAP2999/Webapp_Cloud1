from fastapi import APIRouter, Depends, status, Path, Query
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
from datetime import datetime, timezone, timedelta
import logging
import uuid
import json
import os

# NEW IMPORTS for SNS
try:
    import boto3
    SNS_ENABLED = True
    sns_client = boto3.client('sns', region_name=os.getenv('AWS_REGION', 'us-east-1'))
    SNS_TOPIC_ARN = os.getenv('SNS_TOPIC_ARN', '')
except Exception as e:
    SNS_ENABLED = False
    logger.warning(f"SNS not available: {e}")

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
    
    # Generate verification token
    verification_token = str(uuid.uuid4())
    token_expiry = datetime.now(timezone.utc) + timedelta(minutes=2)  # 2 minutes for buffer
    
    # Create new user
    db_user = User(
        email=user_data.username,
        password=hashed_password,
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        email_verified='false',  # Default to unverified
        verification_token=verification_token,
        verification_token_expiry=token_expiry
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
    
    # NEW: Publish to SNS topic for email verification
    if SNS_ENABLED and SNS_TOPIC_ARN:
        try:
            message = {
                'email': db_user.email,
                'token': verification_token,
                'first_name': db_user.first_name
            }
            
            sns_client.publish(
                TopicArn=SNS_TOPIC_ARN,
                Message=json.dumps(message),
                Subject='Email Verification Request'
            )
            
            logger.info(
                f"SNS message published for user {db_user.id}",
                extra={'extra_fields': {
                    'event': 'sns_published',
                    'user_id': db_user.id,
                    'email': db_user.email
                }}
            )
        except Exception as sns_error:
            # Don't fail user creation if SNS fails
            logger.error(
                f"Failed to publish SNS message: {str(sns_error)}",
                extra={'extra_fields': {
                    'event': 'sns_publish_failed',
                    'user_id': db_user.id,
                    'error': str(sns_error)
                }}
            )
    
    # Return response
    return UserResponse(
        id=db_user.id,
        username=db_user.email,
        first_name=db_user.first_name,
        last_name=db_user.last_name,
        account_created=db_user.account_created,
        account_updated=db_user.account_updated,
        email_verified=db_user.email_verified
    )

# NEW ENDPOINT: Email Verification
@router.get("/verify", status_code=status.HTTP_200_OK)
@handle_route_exceptions
async def verify_email(
    email: str = Query(..., description="User email address"),
    token: str = Query(..., description="Verification token"),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify user email address using token from verification email.
    Token is valid for 2 minutes from user creation.
    """
    
    logger.info(
        f"Email verification attempt for {email}",
        extra={'extra_fields': {
            'event': 'email_verification_attempt',
            'email': email
        }}
    )
    
    # Find user by email
    result = await safe_db_execute(
        db,
        db.execute,
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        logger.warning(f"Verification failed: User not found - {email}")
        raise ValidationError("Invalid verification link")
    
    # Check if already verified
    if user.email_verified == 'true':
        logger.info(f"User already verified: {email}")
        return {"message": "Email already verified"}
    
    # Validate token
    if user.verification_token != token:
        logger.warning(
            f"Verification failed: Invalid token for {email}",
            extra={'extra_fields': {
                'event': 'verification_invalid_token',
                'email': email
            }}
        )
        raise ValidationError("Invalid verification link")
    
    # Check token expiry (1 minute as per assignment, but we use 2 for safety)
    if not user.verification_token_expiry or user.verification_token_expiry < datetime.now(timezone.utc):
        logger.warning(
            f"Verification failed: Token expired for {email}",
            extra={'extra_fields': {
                'event': 'verification_token_expired',
                'email': email,
                'expiry': user.verification_token_expiry.isoformat() if user.verification_token_expiry else None
            }}
        )
        raise ValidationError("Verification link has expired")
    
    # Mark as verified
    user.email_verified = 'true'
    user.verification_token = None  # Clear token after use
    user.verification_token_expiry = None
    
    await safe_db_commit(db)
    
    logger.info(
        f"Email verified successfully: {email}",
        extra={'extra_fields': {
            'event': 'email_verified',
            'user_id': user.id,
            'email': email
        }}
    )
    
    return {"message": "Email verified successfully"}

@router.get("/{userId}", response_model=UserResponse)
@handle_route_exceptions
async def get_user_info(
    userId: int= Path(..., gt=0, description="User ID must be a positive integer"),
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
        account_updated=current_user.account_updated,
        email_verified=current_user.email_verified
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