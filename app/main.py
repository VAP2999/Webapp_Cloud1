
from fastapi import FastAPI
from app.database.connection import create_tables
from app.config import APP_PORT
from app.routes import router
import uvicorn

#Initialize FastAPI app
app = FastAPI(title="Health Check API",docs_url=None,redoc_url=None)

#Include routes
app.include_router(router)

@app.on_event("startup")
async def startup():
    """Initialize database on startup"""
    await create_tables()

if __name__=="__main__":
    uvicorn.run("main:app",host="0.0.0.0",port=APP_PORT)