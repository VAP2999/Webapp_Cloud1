from fastapi import APIRouter,Depends,HTTPException,status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from app.database.connection import get_db
from app.models.user import User
from app.schemas import UserCreate,UserUpdate,UserResponse
from app.auth import hash_password,get_current_user
from datetime import datetime,timezone

router=APIRouter(prefix="/v1/user",tags=["users"])

@router.post("",status_code=status.HTTP_201_CREATED,response_model=UserResponse)
async def create_user(user_data:UserCreate,db:AsyncSession=Depends(get_db)):
    """Create a new user account"""
    
    #Check if user already exists
    existing_user=await db.execute(select(User).where(User.email==user_data.username))
    if existing_user.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    try:
        #hash the password
        hashed_password=hash_password(user_data.password)
        
        #store username as email
        db_user=User(
            email=user_data.username,#username field contains email
            password=hashed_password,
            first_name=user_data.first_name,
            last_name=user_data.last_name
        )
        
        db.add(db_user)
        await db.commit()
        await db.refresh(db_user)
        
        #Return response with username field
        return UserResponse(
            id=db_user.id,
            username=db_user.email, #Return email as username
            first_name=db_user.first_name,
            last_name=db_user.last_name,
            account_created=db_user.account_created,
            account_updated=db_user.account_updated
        )
        
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )

@router.get("/{userId}",response_model=UserResponse)
async def get_user_info(
    userId:int,
    current_user:User=Depends(get_current_user),
    db:AsyncSession=Depends(get_db)
):
    """Get user account information"""
    
    #Users can only access their own information
    if current_user.id!=userId:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own user information"
        )
    
    return UserResponse(
        id=current_user.id,
        username=current_user.email,  #Return email as username
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        account_created=current_user.account_created,
        account_updated=current_user.account_updated
    )

@router.put("/{userId}",status_code=status.HTTP_204_NO_CONTENT)
async def update_user_info(
    userId:int,
    user_update:UserCreate,  #PUT requires all fields per Swagger
    current_user:User=Depends(get_current_user),
    db:AsyncSession=Depends(get_db)
):
    """Update user's account information"""
    
    #Users can only update their own information
    if current_user.id!=userId:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own user information"
        )
    
    if user_update.username != current_user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username cannot be changed"
        )
    
    #Update all fields
    current_user.first_name=user_update.first_name
    current_user.last_name=user_update.last_name
    current_user.password=hash_password(user_update.password)
    current_user.account_updated=datetime.now(timezone.utc)
    
    await db.commit()
    