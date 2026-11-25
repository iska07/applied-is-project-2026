from datetime import date, datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_serializer, field_validator, model_validator

Name = Annotated[str, Field(min_length=2, max_length=100)]
PositiveID = Annotated[int, Field(gt=0)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, from_attributes=True)


class ClientInput(InputModel):
    name: Name
    email: EmailStr
    phone: str = Field(pattern=r"^\+?[0-9 ()-]{7,24}$")

    @field_validator("email")
    @classmethod
    def normalized_email(cls, value):
        return value.lower()


class TrainerInput(InputModel):
    name: Name
    specialty: Name
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalized_email(cls, value):
        return value.lower()


class MembershipInput(InputModel):
    client_id: PositiveID
    plan: str = Field(min_length=2, max_length=80)
    start_date: date
    end_date: date
    price: int = Field(ge=0, le=10000000, strict=True)

    @model_validator(mode="after")
    def valid_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("Дата окончания раньше даты начала")
        return self


class SessionInput(InputModel):
    client_id: PositiveID
    trainer_id: PositiveID
    title: Name
    starts_at: datetime
    duration_minutes: int = Field(default=60, ge=15, le=180, strict=True)

    @field_validator("starts_at")
    @classmethod
    def utc_time(cls, value):
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    @field_serializer("starts_at", when_used="json")
    def serialize_time(self, value):
        return value.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")


class ClientRead(ClientInput):
    id: int


class TrainerRead(TrainerInput):
    id: int


class MembershipRead(MembershipInput):
    id: int


class SessionRead(SessionInput):
    id: int


class Login(InputModel):
    username: str = Field(min_length=3, max_length=60)
    password: str = Field(min_length=1, max_length=128)


class PasswordChange(InputModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)
