from pydantic import BaseModel

from app.schemas.common import EmailNormalizado


class LoginRequest(BaseModel):
    email: EmailNormalizado
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"