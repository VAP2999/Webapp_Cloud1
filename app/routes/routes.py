


from fastapi import APIRouter, Request, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError
from app.models.health_check import HealthCheck
from app.database.connection import get_db

router = APIRouter()

COMMON_HEADERS = {
    "Cache-Control": "no-cache,no-store,must-revalidate",
    "Pragma": "no-cache",
    "X-Content-Type-Options": "nosniff"
}

@router.get("/healthz", status_code=200)
@router.get("/healthz/", status_code=200)
async def health_check(request: Request, db: AsyncSession = Depends(get_db)):
    """Health check endpoint - inserts record and returns status"""

    if request.query_params:
        return Response(content="", status_code=400, headers=COMMON_HEADERS)
    
    body = await request.body()
    if body:
        return Response(content="", status_code=400, headers=COMMON_HEADERS)
    
    try:
        # Force a real connection test - this MUST execute on the database
        await db.execute(text("SELECT 1"))
        
        # Insert health check record
        health_record = HealthCheck()
        db.add(health_record)
        
        # Force the commit to actually hit the database
        await db.commit()
        
        # Force a flush to ensure it's written
        await db.flush()
        
        return Response(content="", status_code=200, headers=COMMON_HEADERS)
        
    except (DBAPIError, OperationalError, Exception) as e:
        try:
            await db.rollback()
        except Exception:
            pass
        return Response(content="", status_code=503, headers=COMMON_HEADERS)

@router.post("/healthz")
@router.put("/healthz")
@router.patch("/healthz")
@router.delete("/healthz")
@router.head("/healthz")
async def method_not_allowed(request: Request):
    """Return 405 for non-GET methods"""
    return Response(content="", status_code=405, headers=COMMON_HEADERS)


# #Catch-all route for any /* paths
# @router.api_route("/{path:path}",methods=["GET","POST","PUT","PATCH","DELETE"])
# async def healthz_bad_request(path: str):
#     """Return 404 for any /healthz/* paths"""
#     return Response(content="",status_code=404,headers=COMMON_HEADERS)


