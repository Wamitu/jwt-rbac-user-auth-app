from pydantic import BaseModel, EmailStr

from schemas.user_schema import UserDetails


class RegisterRequest(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginPendingResponse(BaseModel):
    message: str
    user_id: str


class OTPVerifyRequest(BaseModel):
    user_id: str
    otp: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserDetails


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
