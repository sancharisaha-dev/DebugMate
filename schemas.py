"""Request and AI reply validation."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pydantic.alias_generators import to_camel


Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
Status = Literal["OPEN", "RESOLVED", "IGNORED"]
Method = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]


class Schema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True,
                              str_strip_whitespace=True)


class Login(Schema):
    email: EmailStr
    password: str = Field(min_length=1)

    @field_validator("email")
    @classmethod
    def lower(cls, v):
        return v.lower()


class Register(Login):
    name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def bcrypt_limit(cls, v):
        if len(v.encode()) > 72:  # bcrypt cannot hash more than 72 bytes
            raise ValueError("Password must be at most 72 bytes")
        return v


class ReportCreate(Schema):
    title: str = Field(min_length=3, max_length=120)
    description: str | None = Field(None, max_length=1000)
    raw_error: str = Field(min_length=5, max_length=20000)
    language: str = Field(min_length=2, max_length=50)
    framework: str | None = Field(None, max_length=50)
    endpoint: str | None = Field(None, max_length=200)
    http_method: Method | None = None
    severity: Severity = "MEDIUM"


class ReportUpdate(Schema):
    title: str | None = Field(None, min_length=3, max_length=120)
    description: str | None = Field(None, max_length=1000)
    framework: str | None = Field(None, max_length=50)
    endpoint: str | None = Field(None, max_length=200)
    severity: Severity | None = None
    status: Status | None = None


class AIResult(Schema):
    """Validates the model's reply, so malformed output never reaches the database."""
    summary: str
    root_cause: str
    explanation: str
    severity: Severity
    confidence: int = Field(ge=0, le=100)
    fixes: list[str]
    prevention: list[str]
    tags: list[str] = []
