
import ipaddress
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    EmailStr,
    field_validator,
)

RESERVED_CODES = {
    "api",
    "docs",
    "redoc",
    "health",
}


class LinkCreate(BaseModel):
    url: HttpUrl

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

    @field_validator("url")
    @classmethod
    def validate_destination_url(cls, value):
        # Reject embedded credentials.
        if value.username is not None or value.password is not None:
            raise ValueError(
                "URLs must not contain embedded credentials"
            )

        # Normalize hostname.
        hostname = value.host.lower().rstrip(".").strip("[]")

        # Reject localhost and local network hostnames.
        if (
            hostname == "localhost"
            or hostname.endswith(".localhost")
            or hostname.endswith(".local")
        ):
            raise ValueError(
                "Local network destinations are not allowed"
            )

        # Reject non-public IP addresses.
        try:
            ip = ipaddress.ip_address(hostname)
        except ValueError:
            ip = None

        if ip is not None and not ip.is_global:
            raise ValueError(
                "Private, reserved and non-public IP destinations "
                "are not allowed"
            )

        return value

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

class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(
        min_length=12,
        max_length=128,
    )

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    created_at: datetime