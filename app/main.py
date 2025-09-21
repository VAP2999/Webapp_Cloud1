
from fastapi import FastAPI,Request,status
from app.database.connection import create_tables
from app.config import APP_PORT
from app.routes.routes import router as health_router
from app.routes.user_routes import router as user_router
import uvicorn
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

#Initialize FastAPI app
app = FastAPI(title="Cloud Native Web Application",
    description="RESTful API for user and product management",
    version="1.0.0",docs_url=None,redoc_url=None)

#Include routes
app.include_router(health_router)  
app.include_router(user_router) 

# Custom exception handler to convert 422 to 400
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request:Request,exc:RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail":"Bad Request"}
    )

@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    await create_tables()

if __name__=="__main__":
    uvicorn.run("main:app",host="0.0.0.0",port=APP_PORT,reload=True)