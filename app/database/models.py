"""ORM tables. Relationships are restricted: remove dependent records explicitly."""
from datetime import date, datetime

from sqlalchemy import CheckConstraint, DateTime, UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel


class Client(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True, max_length=100)
    email: str = Field(unique=True, max_length=254)
    phone: str = Field(max_length=24)
    memberships: list["Membership"] = Relationship(back_populates="client", passive_deletes="all")
    sessions: list["TrainingSession"] = Relationship(back_populates="client", passive_deletes="all")


class Trainer(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True, max_length=100)
    specialty: str = Field(max_length=100)
    email: str = Field(unique=True, max_length=254)
    sessions: list["TrainingSession"] = Relationship(back_populates="trainer", passive_deletes="all")


class Membership(SQLModel, table=True):
    __table_args__ = (CheckConstraint("price >= 0"), CheckConstraint("end_date >= start_date"))
    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="client.id", index=True, ondelete="RESTRICT")
    plan: str = Field(max_length=80)
    start_date: date
    end_date: date
    price: int  # Whole KZT, avoiding floating-point rounding.
    client: Client | None = Relationship(back_populates="memberships")


class TrainingSession(SQLModel, table=True):
    __table_args__ = (
        CheckConstraint("duration_minutes >= 15 AND duration_minutes <= 180"),
        UniqueConstraint("trainer_id", "starts_at"),
        UniqueConstraint("client_id", "starts_at"),
    )
    id: int | None = Field(default=None, primary_key=True)
    client_id: int = Field(foreign_key="client.id", index=True, ondelete="RESTRICT")
    trainer_id: int = Field(foreign_key="trainer.id", index=True, ondelete="RESTRICT")
    title: str = Field(max_length=100)
    starts_at: datetime = Field(index=True, sa_type=DateTime)  # Explicit naive UTC storage.
    duration_minutes: int = 60
    client: Client | None = Relationship(back_populates="sessions")
    trainer: Trainer | None = Relationship(back_populates="sessions")


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True, max_length=60)
    password_hash: str
    role: str = "viewer"
    failed_attempts: int = 0
    locked_until: datetime | None = Field(default=None, sa_type=DateTime)


class AccessToken(SQLModel, table=True):
    digest: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    expires_at: datetime = Field(sa_type=DateTime)
