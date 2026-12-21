from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class RevocationCreate(BaseModel):
    certificate_uid: str = Field(..., min_length=2, max_length=100)
    reason: str = Field(..., min_length=3, max_length=255)
    authority_remarks: Optional[str] = Field(None, max_length=2000)


class RevocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    certificate_id: int
    certificate_uid: str
    reason: str
    authority_remarks: Optional[str] = None
    revoked_at: datetime
    revoked_by_user_id: Optional[int] = None
