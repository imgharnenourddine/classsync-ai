from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr

from app.users.models import UserRole


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    display_name: str
    role: UserRole
    created_at: AwareDatetime
    updated_at: AwareDatetime
