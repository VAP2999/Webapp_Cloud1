from sqlalchemy import Column, String, DateTime, Integer, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

# Import Base from connection to ensure consistency
from app.database.connection import Base

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    description = Column(String(1000), nullable=False)
    sku = Column(String(100), unique=True, nullable=False)
    manufacturer = Column(String(255), nullable=False)
    quantity = Column(Integer, nullable=False, default=0)
    date_added = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    date_last_updated = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Relationship to User model
    owner = relationship("User", back_populates="products")
    images = relationship("Image", back_populates="product", cascade="all, delete-orphan", passive_deletes=True)