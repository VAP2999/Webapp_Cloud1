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


# Product Schemas
class ProductCreate(BaseModel):
    name: str
    description: str
    sku: str
    manufacturer: str
    quantity: int
    
    @validator('quantity')
    def validate_quantity(cls, v):
        if v < 0:
            raise ValueError('Quantity cannot be less than 0')
        if v > 100:  # Added maximum constraint
            raise ValueError('Quantity cannot be greater than 100')
 
        return v
    
    @validator('name', 'description', 'sku', 'manufacturer')
    def validate_strings(cls, v):
        if not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    sku: Optional[str] = None
    manufacturer: Optional[str] = None
    quantity: Optional[int] = None
    
    @validator('quantity')
    def validate_quantity(cls, v):
        if v is not None and v < 0:
            raise ValueError('Quantity cannot be less than 0')
        if v > 100:  # Added maximum constraint
            raise ValueError('Quantity cannot be greater than 100')
        return v
    
    @validator('name', 'description', 'sku', 'manufacturer')
    def validate_strings(cls, v):
        if v is not None and not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip() if v else None

class ProductResponse(BaseModel):
    id: int
    name: str
    description: str
    sku: str
    manufacturer: str
    quantity: int
    date_added: datetime
    date_last_updated: datetime
    owner_user_id: int
    
    class Config:
        from_attributes = True