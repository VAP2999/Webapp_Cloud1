from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError, OperationalError, IntegrityError, ProgrammingError
import asyncpg
import logging
from app.database.connection import create_tables
from app.config import APP_PORT
from app.routes.routes import router as health_router
from app.routes.user_routes import router as user_router
from app.routes.product_routes import router as product_router
from app.routes.image_routes import router as image_router
from app.middleware.metrics_middleware import MetricsMiddleware
from app.logging_config import setup_logging
import uvicorn

from fastapi import Request, status
from fastapi.responses import JSONResponse
import logging




# Setup logging FIRST
setup_logging()
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Cloud Native Web Application",
    description="RESTful API for user, product, and image management",  
    version="1.0.0",
    docs_url=None,
    redoc_url=None
)

# Add metrics middleware
app.add_middleware(MetricsMiddleware)

# Include routes
app.include_router(health_router)  
app.include_router(user_router) 
app.include_router(product_router)
app.include_router(image_router)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Convert FastAPI validation errors (422) to Bad Request (400)"""
    logger.warning(f"Validation error for {request.method} {request.url.path}: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Bad Request"}
    )

@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    logger.info("Application startup - initializing database")
    try:
        await create_tables()
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}", exc_info=True)
        raise

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    logger.info("Application shutdown")


@app.middleware("http")
async def log_unauthorized_requests(request: Request, call_next):
    """Log 401 responses when no Authorization header is provided"""
    response = await call_next(request)
    
    # Log 401s that happen before route handlers (missing auth)
    if response.status_code == 401 and not request.headers.get("Authorization"):
        logger.warning(
            f"Authentication failed: No credentials provided for {request.method} {request.url.path}",
            extra={'extra_fields': {
                'event': 'authentication_failed',
                'reason': 'no_credentials',
                'method': request.method,
                'path': request.url.path,
                'status_code': 401
            }}
        )
    
    return response

if __name__ == "__main__":
    logger.info(f"Starting application on port {APP_PORT}")
    uvicorn.run("main:app", host="0.0.0.0", port=APP_PORT, reload=True)