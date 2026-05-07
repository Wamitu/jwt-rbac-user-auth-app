import math
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from core.dependencies import get_current_user, require_admin, require_super_admin
from core.security import hash_password, verify_password
from db.models.user import User
from db.session import get_db
from schemas.auth_schema import ChangePasswordRequest
from schemas.user_schema import PaginatedUserResponse, UserDetails, UserUpdate

router = APIRouter()


# ── Own profile ──────────────────────────────────────────────────────────────

@router.get("/me", response_model=UserDetails)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserDetails)
def update_my_profile(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.email and payload.email != current_user.email:
        if db.query(User).filter(User.email == payload.email).first():
            raise HTTPException(status_code=409, detail="Email already taken")
        current_user.email = payload.email
    if payload.phone and payload.phone != current_user.phone:
        if db.query(User).filter(User.phone == payload.phone).first():
            raise HTTPException(status_code=409, detail="Phone already taken")
        current_user.phone = payload.phone
    if payload.first_name:
        current_user.first_name = payload.first_name
    if payload.last_name:
        current_user.last_name = payload.last_name
    db.commit()
    db.refresh(current_user)
    return current_user


@router.put("/me/password")
def change_my_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully"}


# ── Admin: list & inspect users ───────────────────────────────────────────────

@router.get("/", response_model=PaginatedUserResponse)
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User).filter(User.is_archived.is_(False))
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedUserResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 1,
    )


@router.get("/{user_id}", response_model=UserDetails)
def get_user(
    user_id: UUID,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id, User.is_archived.is_(False)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# ── Admin: update a user ──────────────────────────────────────────────────────

@router.put("/{user_id}", response_model=UserDetails)
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id, User.is_archived.is_(False)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.first_name:
        user.first_name = payload.first_name
    if payload.last_name:
        user.last_name = payload.last_name
    if payload.email and payload.email != user.email:
        if db.query(User).filter(User.email == payload.email).first():
            raise HTTPException(status_code=409, detail="Email already taken")
        user.email = payload.email
    if payload.phone and payload.phone != user.phone:
        if db.query(User).filter(User.phone == payload.phone).first():
            raise HTTPException(status_code=409, detail="Phone already taken")
        user.phone = payload.phone
    db.commit()
    db.refresh(user)
    return user


# ── Admin: activate / deactivate ─────────────────────────────────────────────

@router.post("/{user_id}/activate", response_model=UserDetails)
def activate_user(
    user_id: UUID,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id, User.is_archived.is_(False)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = True
    db.commit()
    db.refresh(user)
    return user


@router.post("/{user_id}/deactivate", response_model=UserDetails)
def deactivate_user(
    user_id: UUID,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id, User.is_archived.is_(False)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if str(user.id) == str(current_admin.id):
        raise HTTPException(status_code=400, detail="Cannot deactivate your own account")
    user.is_active = False
    db.commit()
    db.refresh(user)
    return user


# ── Super-admin: archive (soft-delete) ───────────────────────────────────────

@router.delete("/{user_id}")
def archive_user(
    user_id: UUID,
    current_admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id, User.is_archived.is_(False)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if str(user.id) == str(current_admin.id):
        raise HTTPException(status_code=400, detail="Cannot archive your own account")
    user.is_archived = True
    user.is_active = False
    db.commit()
    return {"message": "User archived successfully"}
