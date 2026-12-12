
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AnyHttpUrl,
    field_validator,
)

RESERVED_CODES = {
    "api",
    "docs",
    "redoc",
    "health",
}


class LinkCreate(BaseModel):
    url: AnyHttpUrl

    @field_validator("url")
    @classmethod
    def validate_url(cls, value):
        if value.username is not None or value.password is not None:
            raise ValueError(
                "URLs must not contain embedded credentials"
            )

        return value
    custom_code: str | None = Field(
        default=None,
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9_-]+$",
    )

    ttl_seconds: int | None = Field(
        default=None,
        gt=0,
        le=31536000,
    )

    @field_validator("custom_code")
    @classmethod
    def validate_custom_code(cls, value):
        if value is not None and value.lower() in RESERVED_CODES:
            raise ValueError("This short code is reserved")

        return value


class LinkResponse(BaseModel):
    code: str
    short_url: str
    original_url: str
    created_at: datetime
    expires_at: datetime | None
    hit_count: int


class LinkMetadata(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    original_url: str
    owner_id: str
    created_at: datetime
    expires_at: datetime | None
    hit_count: int


class StatsResponse(BaseModel):
    total_links: int
    active_links: int
    expired_links: int
    total_hits: int
