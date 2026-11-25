"""Typed CRUD plumbing with explicit domain invariants."""
from datetime import timedelta
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import ValidationError, create_model
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select
from app.database.db import get_session, write_lock
from app.database.models import Client, Membership, Trainer, TrainingSession, User
from app.schemas import ClientInput, ClientRead, InputModel, MembershipInput, MembershipRead, SessionInput, SessionRead, TrainerInput, TrainerRead
from app.security import admin_user, current_user

router = APIRouter()


def find(session, model, record_id):
    record = session.get(model, record_id)
    if record is None:
        raise HTTPException(404, "Запись не найдена")
    return record


def validate_relations(session, model, data, record_id=None):
    if model in (Membership, TrainingSession):
        find(session, Client, data["client_id"])
    if model is TrainingSession:
        find(session, Trainer, data["trainer_id"])
        day = (data["starts_at"] + timedelta(hours=5)).date()
        membership = session.exec(select(Membership).where(Membership.client_id == data["client_id"],
            Membership.start_date <= day, Membership.end_date >= day)).first()
        if membership is None:
            raise HTTPException(409, "На дату тренировки у клиента нет действующего абонемента")
        end = data["starts_at"] + timedelta(minutes=data["duration_minutes"])
        candidates = session.exec(select(TrainingSession).where(
            or_(TrainingSession.client_id == data["client_id"], TrainingSession.trainer_id == data["trainer_id"]),
            TrainingSession.starts_at < end, TrainingSession.starts_at > data["starts_at"] - timedelta(minutes=180))).all()
        for other in candidates:
            if other.id != record_id and other.starts_at + timedelta(minutes=other.duration_minutes) > data["starts_at"]:
                raise HTTPException(409, "Клиент или тренер занят в это время")
    if model is Membership and record_id:
        old = session.get(Membership, record_id)
        for booking in session.exec(select(TrainingSession).where(TrainingSession.client_id == old.client_id)).all():
            day = (booking.starts_at + timedelta(hours=5)).date()
            alternative = session.exec(select(Membership).where(Membership.client_id == old.client_id,
                Membership.id != record_id, Membership.start_date <= day, Membership.end_date >= day)).first()
            covered = data["client_id"] == old.client_id and data["start_date"] <= day <= data["end_date"]
            if not covered and alternative is None:
                raise HTTPException(409, "Изменение оставит тренировку без абонемента")


def commit(session):
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Запись дублируется или используется в связанных данных") from None


def register(resource, model, input_schema, read_schema):
    patch_schema = create_model(input_schema.__name__.replace("Input", "Patch"), __base__=InputModel,
        **{name: (field.annotation | None, None) for name, field in input_schema.model_fields.items()})
    api = APIRouter(prefix=f"/{resource}", tags=[resource])

    def listing(q: str = Query("", max_length=100), client_id: int | None = Query(None, gt=0),
                trainer_id: int | None = Query(None, gt=0), offset: int = Query(0, ge=0),
                limit: int = Query(100, ge=1, le=500), order: Literal["asc", "desc"] = "asc",
                user: User = Depends(current_user), session: Session = Depends(get_session)):
        key = "name" if hasattr(model, "name") else "title" if hasattr(model, "title") else "plan"
        statement = select(model)
        if client_id is not None and hasattr(model, "client_id"):
            statement = statement.where(model.client_id == client_id)
        if trainer_id is not None and hasattr(model, "trainer_id"):
            statement = statement.where(model.trainer_id == trainer_id)
        records = session.exec(statement).all()
        # Unicode casefold handles Cyrillic, unlike SQLite's built-in LOWER.
        if q.strip():
            records = [r for r in records if q.strip().casefold() in getattr(r, key).casefold()]
        sort_key = "starts_at" if model is TrainingSession else key
        records.sort(key=lambda r: (str(getattr(r, sort_key)).casefold(), r.id), reverse=order == "desc")
        return records[offset:offset + limit]

    def detail(record_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
        return find(session, model, record_id)

    def create(payload: input_schema, user: User = Depends(admin_user), session: Session = Depends(get_session)):
        write_lock(session)
        data = payload.model_dump()
        validate_relations(session, model, data)
        record = model(**data)
        session.add(record)
        commit(session)
        session.refresh(record)
        return record

    def update_impl(record_id, payload, session, partial):
        write_lock(session)
        record = find(session, model, record_id)
        changes = payload.model_dump(exclude_unset=partial)
        if not changes:
            raise HTTPException(422, "Передайте хотя бы одно поле")
        data = {key: getattr(record, key) for key in input_schema.model_fields}
        data.update(changes)
        try:
            data = input_schema.model_validate(data).model_dump()
        except ValidationError:
            raise HTTPException(422, "Проверьте обязательные поля, даты и числовые значения") from None
        validate_relations(session, model, data, record_id)
        for key, value in data.items():
            setattr(record, key, value)
        session.add(record)
        commit(session)
        session.refresh(record)
        return record

    def patch(record_id: int, payload: patch_schema, user: User = Depends(admin_user), session: Session = Depends(get_session)):
        return update_impl(record_id, payload, session, True)

    def replace(record_id: int, payload: input_schema, user: User = Depends(admin_user), session: Session = Depends(get_session)):
        return update_impl(record_id, payload, session, False)

    def delete(record_id: int, user: User = Depends(admin_user), session: Session = Depends(get_session)):
        write_lock(session)
        record = find(session, model, record_id)
        if model is Membership:
            for booking in session.exec(select(TrainingSession).where(TrainingSession.client_id == record.client_id)).all():
                day = (booking.starts_at + timedelta(hours=5)).date()
                other = session.exec(select(Membership).where(Membership.client_id == record.client_id,
                    Membership.id != record_id, Membership.start_date <= day, Membership.end_date >= day)).first()
                if other is None:
                    raise HTTPException(409, "Сначала удалите связанные тренировки или добавьте другой абонемент")
        session.delete(record)
        commit(session)
        return Response(status_code=204)

    for path, endpoint, methods, schema, status in [
        ("", listing, ["GET"], list[read_schema], 200), ("/{record_id}", detail, ["GET"], read_schema, 200),
        ("", create, ["POST"], read_schema, 201), ("/{record_id}", patch, ["PATCH"], read_schema, 200),
        ("/{record_id}", replace, ["PUT"], read_schema, 200), ("/{record_id}", delete, ["DELETE"], None, 204)]:
        api.add_api_route(path, endpoint, methods=methods, response_model=schema, status_code=status, name=f"{endpoint.__name__}_{resource}")
    router.include_router(api)


register("clients", Client, ClientInput, ClientRead)
register("trainers", Trainer, TrainerInput, TrainerRead)
register("memberships", Membership, MembershipInput, MembershipRead)
register("sessions", TrainingSession, SessionInput, SessionRead)
