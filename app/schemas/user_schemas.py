from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import datetime
import re


class UserCreate(BaseModel):
    username: EmailStr
    password: str
    first_name: str
    last_name: str
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
     
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
   
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')

        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
      
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character (!@#$%^&*(),.?":{}|<>)')
        
        return v
    
    @field_validator('first_name', 'last_name')
    @classmethod
    def validate_names(cls, v, info):
        if not v.strip():
            field_name = info.field_name.replace("_", " ").title()
            raise ValueError(f'{field_name} cannot be empty')

        if not re.match(r"^[a-zA-Z\s\-']+$", v.strip()):
            field_name = info.field_name.replace("_", " ").title()
            raise ValueError(f'{field_name} can only contain letters, spaces, hyphens, and apostrophes')
 
        name = v.strip()
        field_name = info.field_name.replace("_", " ").title()
        if len(name) < 1:
            raise ValueError(f'{field_name} must be at least 1 character long')
        if len(name) > 50:
            raise ValueError(f'{field_name} cannot exceed 50 characters')
        
        return name

class UserUpdate(BaseModel):
    username: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    password: Optional[str] = None
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if v is None:
            return v
            
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
   
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
  
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
   
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character (!@#$%^&*(),.?":{}|<>)')
        
        return v
    
    @field_validator('first_name', 'last_name')
    @classmethod
    def validate_names(cls, v, info):
        if v is None:
            return v
            
        if not v.strip():
            field_name = info.field_name.replace("_", " ").title()
            raise ValueError(f'{field_name} cannot be empty')
       
        if not re.match(r"^[a-zA-Z\s\-']+$", v.strip()):
            field_name = info.field_name.replace("_", " ").title()
            raise ValueError(f'{field_name} can only contain letters, spaces, hyphens, and apostrophes')
        name = v.strip()
        field_name = info.field_name.replace("_", " ").title()
        if len(name) < 1:
            raise ValueError(f'{field_name} must be at least 1 character long')
        if len(name) > 50:
            raise ValueError(f'{field_name} cannot exceed 50 characters')
        
        return name

class UserResponse(BaseModel):
    id: int
    username: str 
    first_name: str
    last_name: str
    account_created: datetime
    account_updated: datetime
    email_verified: Optional[str] = 'false'  # NEW FIELD - Optional for backward compatibility
    
    
    class Config:
        from_attributes = True