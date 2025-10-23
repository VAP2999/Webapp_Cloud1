from pydantic import BaseModel, field_validator, ConfigDict
from datetime import datetime
from typing import Optional

class ImageResponse(BaseModel):
    """
    Response schema for image.
    Only returns fields specified in the base schema.
    """
    image_id: int
    product_id: int
    file_name: str
    date_created: datetime
    s3_bucket_path: str
    
    # Use ConfigDict instead of inner Config class (Pydantic v2)
    model_config = ConfigDict(
        from_attributes=True,
        # Explicitly exclude fields not in schema
        extra='ignore'  # This ignores extra fields from the model
    )

class ImageUpload(BaseModel):
    """Schema for validating image upload metadata"""
    file_name: str
    
    @field_validator('file_name')
    @classmethod
    def validate_filename(cls, v):
        if not v.strip():
            raise ValueError('Filename cannot be empty')
        
        # Validate file extension
        allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}
        if not any(v.lower().endswith(ext) for ext in allowed_extensions):
            raise ValueError(f'File must have one of these extensions: {", ".join(allowed_extensions)}')
        
        return v.strip()