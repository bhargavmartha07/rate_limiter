from pydantic import BaseModel, Field


class ClientRegistrationRequest(BaseModel):
    clientId: str = Field(min_length=1)
    apiKey: str = Field(min_length=1)
    maxRequests: int = Field(ge=1)
    windowSeconds: int = Field(ge=1)


class ClientRegistrationResponse(BaseModel):
    clientId: str
    maxRequests: int
    windowSeconds: int


class ErrorResponse(BaseModel):
    error: str
