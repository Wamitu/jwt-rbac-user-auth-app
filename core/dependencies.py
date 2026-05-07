from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from core.security import decode_token
from db.models.user import User
from db.session import get_db

bearer = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    try:
        payload = decode_token(credentials.credentials)
        user_id: str | None = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token payload")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = (
        db.query(User)
        .filter(User.id == user_id, User.is_active.is_(True), User.is_archived.is_(False))
        .first()
    )
    if not user:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user


def require_roles(*roles: str):
    """Factory that returns a dependency enforcing one of the given role titles."""
    async def _guard(user: User = Depends(get_current_user)) -> User:
        if user.role.title not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return _guard


require_admin = require_roles("super_admin", "admin")
require_super_admin = require_roles("super_admin")
