from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional

class ImageResponse(BaseModel):
    """
    Response schema for image with S3 metadata.
    As per Assignment 6: Object metadata must be stored in the database.
    """
    image_id: int
    product_id: int
    file_name: str
    date_created: datetime
    s3_bucket_path: str
    
    # S3 Object Metadata (as per AWS HeadObject response)
    content_type: str  # MIME type
    content_length: int  # Size in bytes
    etag: Optional[str] = None  # MD5 hash from S3
    last_modified: Optional[datetime] = None  # From S3
    
    class Config:
        from_attributes = True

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