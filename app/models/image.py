from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, BigInteger
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database.connection import Base

class Image(Base):
   
    __tablename__ = "images"
    
    # Primary key
    image_id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Foreign key to products table
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    
    # File information
    file_name = Column(String(255), nullable=False)
    
    # S3 metadata fields (as per AWS HeadObject response)
    s3_bucket_path = Column(String(500), nullable=False, unique=True)  # Full S3 URL: s3://bucket/key
    
    # Content metadata
    content_type = Column(String(100), nullable=False)  # e.g., "image/jpeg"
    content_length = Column(BigInteger, nullable=False)  # Size in bytes
    
    # ETag for versioning/integrity (returned by S3)
    etag = Column(String(100), nullable=True)  # MD5 hash from S3
    
    # Timestamps
    date_created = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    last_modified = Column(DateTime(timezone=True), nullable=True)  # From S3 LastModified
    
    # Relationship to Product model
    product = relationship("Product", back_populates="images",passive_deletes=True)