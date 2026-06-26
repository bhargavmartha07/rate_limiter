from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.database import get_db
from schemas.client_schema import ClientRegistrationRequest, ClientRegistrationResponse, ErrorResponse
from repositories.client_repository import ClientRepository, DuplicateClientError
from services.client_service import ClientService

router = APIRouter()


def get_client_service(db: Session = Depends(get_db)):
    return ClientService(ClientRepository(db))


@router.post(
    "/clients",
    status_code=201,
    response_model=ClientRegistrationResponse,
    responses={409: {"model": ErrorResponse}, 400: {"model": ErrorResponse}},
)
def register_client(body: ClientRegistrationRequest, service: ClientService = Depends(get_client_service)):
    try:
        return service.register(
            client_id=body.clientId,
            api_key=body.apiKey,
            max_requests=body.maxRequests,
            window_seconds=body.windowSeconds,
        )
    except DuplicateClientError:
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=409,
            content={"error": "Client ID or API Key already exists"},
        )
