from pydantic import BaseModel, Field


class RateLimitCheckRequest(BaseModel):
    clientId: str = Field(min_length=1)
    path: str = Field(min_length=1)


class RateLimitAllowedResponse(BaseModel):
    allowed: bool
    remainingRequests: int
    resetTime: str


class RateLimitDeniedResponse(BaseModel):
    allowed: bool
    retryAfter: int
    resetTime: str
