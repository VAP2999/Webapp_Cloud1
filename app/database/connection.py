
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.config import DATABASE_URL
from sqlalchemy.ext.declarative import declarative_base

# Create a single Base for all models
Base = declarative_base()

# Create engine with connection health checks
engine = create_async_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # Test connections before using them
    pool_size=5,
    max_overflow=10,
    pool_recycle=3600,
    echo=False,
    connect_args={
        "timeout": 5,  # 5 second connection timeout
        "command_timeout": 5,  # 5 second command timeout
        "ssl": "require",
    }
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def create_tables():
    """Create database tables on startup"""
    from app.models.health_check import HealthCheck
    from app.models.user import User
    from app.models.product import Product  
    from app.models.image import Image
    
    print("Creating tables")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    """Get async database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()