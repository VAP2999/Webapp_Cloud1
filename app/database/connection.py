from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from app.models.health_check import Base
from app.config import DATABASE_URL
from sqlalchemy.ext.declarative import declarative_base



#create a single Base for all models
Base=declarative_base()


engine=create_async_engine(DATABASE_URL)
AsyncSessionLocal=async_sessionmaker(engine,class_=AsyncSession)

async def create_tables():
    """Create database tables on startup"""
    from app.models.health_check import HealthCheck
    from app.models.user import User
    from app.models.product import Product  
    
    print("Creating tables")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    """Get async database session"""
    async with AsyncSessionLocal() as session:
        yield session
