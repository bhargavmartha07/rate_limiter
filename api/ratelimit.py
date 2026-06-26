from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from config.database import get_db
from schemas.ratelimit_schema import RateLimitCheckRequest
from repositories.client_repository import ClientRepository
from repositories.cache_repository import CacheRepository
from services.rate_limit_service import RateLimitService
from services.redis_lua_service import RedisLuaService

router = APIRouter()


def get_rate_limit_service(db: Session = Depends(get_db)):
    return RateLimitService(ClientRepository(db), CacheRepository(), RedisLuaService())


@router.post("/ratelimit/check")
def check_rate_limit(body: RateLimitCheckRequest, service: RateLimitService = Depends(get_rate_limit_service)):
    result = service.check(client_id=body.clientId, path=body.path)

    if result["allowed"]:
        return JSONResponse(status_code=200, content=result)

    return JSONResponse(status_code=429, content=result)
