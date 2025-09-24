from sqlalchemy import Column,Integer,DateTime
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime,timezone

from app.database.connection import Base

class HealthCheck(Base):
    __tablename__="health_checks"
    
    check_id=Column(Integer,primary_key=True,autoincrement=True)
    check_datetime=Column(DateTime(timezone=True),nullable=False,default=lambda:datetime.now(timezone.utc))