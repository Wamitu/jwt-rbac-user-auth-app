import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from core.dependencies import get_current_user
from core.otp import generate_otp, store_otp, verify_and_clear_otp
from core.security import create_access_token, hash_password, verify_password
from db.models.audit_log import AuditLog
from db.models.login_activity import LoginActivity
from db.models.role import Role
from db.models.user import User
from db.session import get_db
from schemas.auth_schema import (
    LoginPendingResponse,
    LoginRequest,
    OTPVerifyRequest,
    RegisterRequest,
    TokenResponse,
)
from schemas.user_schema import UserDetails
from utils.email_client import send_email

router = APIRouter()


@router.post("/register", response_model=UserDetails, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    if db.query(User).filter(User.phone == payload.phone).first():
        raise HTTPException(status_code=409, detail="Phone already registered")

    default_role = db.query(Role).filter(Role.title == "user", Role.is_archived.is_(False)).first()
    if not default_role:
        raise HTTPException(status_code=500, detail="Default role not found — run the seed script first")

    user = User(
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        phone=payload.phone,
        hashed_password=hash_password(payload.password),
        role_id=default_role.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=LoginPendingResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.email == payload.email,
        User.is_archived.is_(False),
    ).first()

    # Constant-time path: always verify even when user not found to avoid timing attacks
    dummy_hash = "$2b$12$KIXTFnOe6PJ3.3sLdBJJdOeK1x5rQZ9QZR8Y1q2Y5PqL5kJxHp0Wy"
    candidate_hash = user.hashed_password if user else dummy_hash
    password_ok = verify_password(payload.password, candidate_hash)

    if not user or not password_ok:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated")

    otp = generate_otp()
    store_otp(str(user.id), otp)

    try:
        send_email(
            recipient=user.email,
            subject="Your login OTP",
            message=(
                f"Hi {user.first_name},\n\n"
                f"Your one-time password is: {otp}\n\n"
                f"It expires in 10 minutes. Do not share it with anyone."
            ),
        )
    except Exception:
        # Log but don't block — in dev the OTP can be read from Redis
        pass

    return LoginPendingResponse(message="OTP sent to your email address", user_id=str(user.id))


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(payload: OTPVerifyRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.id == payload.user_id,
        User.is_active.is_(True),
        User.is_archived.is_(False),
    ).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_and_clear_otp(payload.user_id, payload.otp):
        raise HTTPException(status_code=401, detail="Invalid or expired OTP")

    ip = request.client.host if request.client else "unknown"

    activity = LoginActivity(user_id=user.id, timestamp=datetime.utcnow())
    db.add(activity)

    audit = AuditLog(
        user_id=user.id,
        method="POST",
        path="/api/auth/verify-otp",
        status_code="200",
        ip_address=ip,
        request_body=json.dumps({"user_id": payload.user_id}),
        response_body=json.dumps({"event": "login_success", "email": user.email}),
    )
    db.add(audit)
    db.commit()

    token = create_access_token(str(user.id), user.role.title)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserDetails.model_validate(user),
    )


@router.get("/me", response_model=UserDetails)
def me(current_user: User = Depends(get_current_user)):
    return current_user
