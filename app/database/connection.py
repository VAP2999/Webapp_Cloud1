from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from app.models.health_check import Base
from app.config import DATABASE_URL


engine=create_async_engine(DATABASE_URL)
AsyncSessionLocal=async_sessionmaker(engine,class_=AsyncSession)

async def create_tables():
    """Create database tables on startup"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    """Get async database session"""
    async with AsyncSessionLocal() as session:
        yield session
