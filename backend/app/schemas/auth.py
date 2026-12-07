from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    token: str
    logged_in_at: str
    permissions: dict[str, list[str]] = Field(default_factory=dict)
