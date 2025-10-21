from sqlalchemy import Column,String,DateTime,Integer
from datetime import datetime,timezone
from sqlalchemy.orm import relationship
import re

from app.database.connection import Base

class User(Base):
    __tablename__="users"
    
    id=Column(Integer,primary_key=True,autoincrement=True)
    email=Column(String(255),unique=True,nullable=False,index=True)
    password=Column(String(128),nullable=False) #BCrypt hash
    first_name=Column(String(100),nullable=False)
    last_name=Column(String(100),nullable=False)
    account_created=Column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))
    account_updated=Column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc),onupdate=lambda:datetime.now(timezone.utc))
    
    products = relationship("Product", back_populates="owner")

    @staticmethod
    def is_valid_email(email:str)->bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None