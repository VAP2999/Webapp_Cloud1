from pydantic import BaseModel,EmailStr,validator
from typing import Optional
from datetime import datetime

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