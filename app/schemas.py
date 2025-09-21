from pydantic import BaseModel,EmailStr,validator
from typing import Optional
from datetime import datetime


# User Schemas
class UserCreate(BaseModel):
    username:EmailStr#it will be treated as email
    password:str
    first_name:str
    last_name:str
    
    @validator('password')
    def validate_password(cls,v):
        if len(v)<8:
            raise ValueError('Password must be at least 8 characters long')
        return v
    
    @validator('first_name','last_name')
    def validate_names(cls,v):
        if not v.strip():
            raise ValueError('Name cannot be empty')
        return v.strip()

class UserUpdate(BaseModel):
    first_name:Optional[str]=None
    last_name:Optional[str]=None
    password:Optional[str]=None
    
    @validator('password')
    def validate_password(cls,v):
        if v is not None and len(v)<8:
            raise ValueError('Password must be at least 8 characters long')
        return v
    
    @validator('first_name','last_name')
    def validate_names(cls,v):
        if v is not None and not v.strip():
            raise ValueError('Name cannot be empty')
        return v.strip() if v else None

class UserResponse(BaseModel):
    id:int
    username:str #it will show email
    first_name:str
    last_name:str
    account_created:datetime
    account_updated:datetime
    
    class Config:
        from_attributes=True

