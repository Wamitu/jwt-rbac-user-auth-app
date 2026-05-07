from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from schemas.roles_schema import RoleDetails


class UserDetails(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: str
    phone: str
    role_id: UUID
    role: Optional[RoleDetails] = None
    is_active: bool
    is_archived: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None


class PaginatedUserResponse(BaseModel):
    items: List[UserDetails]
    total: int
    page: int
    page_size: int
    pages: int
