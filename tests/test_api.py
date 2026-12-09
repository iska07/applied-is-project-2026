from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select
from app.database import db
from app.database.models import AccessToken, Client, Membership, TrainingSession
from app.security import now
from tests.conftest import TEST_PASSWORD


def test_health_and_openapi(api):
    assert api.get("/health").json() == {"status": "ok"}
    schema = api.get("/openapi.json").json()
    for resource in ("clients", "trainers", "memberships", "sessions"):
        assert set(schema["paths"][f"/{resource}/{{record_id}}"]).issuperset({"get", "put", "patch", "delete"})


@pytest.mark.parametrize("resource", ["clients", "trainers", "memberships", "sessions"])
def test_list_requires_authentication(api, resource):
    api.headers.pop("Authorization")
    assert api.get(f"/{resource}").status_code == 401


def test_client_crud(api):
    payload = {"name": "  Алия Тест  ", "email": "Alia@Example.com", "phone": "+77001234567"}
    created = api.post("/clients", json=payload)
    assert created.status_code == 201
    record = created.json()
    assert record["name"] == "Алия Тест" and record["email"] == "alia@example.com"
    path = f"/clients/{record['id']}"
    assert api.get(path).json() == record
    assert api.patch(path, json={"name": "Алия Новая"}).json()["name"] == "Алия Новая"
    payload["name"] = "Алия Обновлённая"
    assert api.put(path, json=payload).json()["name"] == payload["name"]
    assert api.delete(path).status_code == 204
    assert api.get(path).status_code == 404


@pytest.mark.parametrize("field,value", [("name", " "), ("name", "x" * 101), ("email", "bad"), ("phone", "abc"), ("name", None)])
def test_invalid_client_input(api, field, value):
    payload = {"name": "Valid Name", "email": "valid@example.com", "phone": "+77001234567"}
    payload[field] = value
    assert api.post("/clients", json=payload).status_code == 422
    assert api.get("/clients").json() == []


def test_duplicates_and_transaction_rollback(api, records):
    duplicate = {k: v for k, v in records["client"].items() if k != "id"}
    assert api.post("/clients", json=duplicate).status_code == 409
    duplicate["email"] = "different@example.com"
    assert api.post("/clients", json=duplicate).status_code == 201
    assert len(api.get("/clients").json()) == 2


def test_search_sort_pagination_and_injection(api, records):
    api.post("/clients", json={"name": "Алия Новая", "email": "new@example.com", "phone": "+77000000002"})
    assert api.get("/clients", params={"q": "АЛИЯ"}).json()[0]["name"] == "Алия Новая"
    assert len(api.get("/clients", params={"limit": 1, "offset": 1}).json()) == 1
    assert api.get("/clients", params={"q": "' OR 1=1 --"}).json() == []
    assert api.get("/clients", params={"order": "desc"}).json()[0]["name"] == "Тестовый Клиент"
    assert api.get("/clients", params={"limit": 501}).status_code == 422
    assert api.get("/clients", params={"offset": -1}).status_code == 422


def test_empty_null_and_unknown_patch(api, records):
    path = f"/clients/{records['client']['id']}"
    for payload in ({}, {"name": None}, {"name": " "}, {"id": 999}, {"role": "admin"}):
        assert api.patch(path, json=payload).status_code == 422
    assert api.get(path).json() == records["client"]


def test_membership_validation_and_fk(api, records):
    payload = {k: v for k, v in records["membership"].items() if k != "id"}
    for patch in ({"price": -1}, {"price": 1.5}, {"end_date": "2025-01-01"}):
        assert api.post("/memberships", json={**payload, **patch}).status_code == 422
    assert api.post("/memberships", json={**payload, "client_id": 999}).status_code == 404


def test_restricted_parent_delete(api, records):
    assert api.delete(f"/clients/{records['client']['id']}").status_code == 409
    assert api.get(f"/clients/{records['client']['id']}").status_code == 200


def test_booking_lifecycle_and_timezone(api, records, booking):
    response = api.post("/sessions", json=booking)
    assert response.status_code == 201
    record = response.json()
    assert record["starts_at"] == "2026-12-01T05:00:00Z"
    path = f"/sessions/{record['id']}"
    assert api.patch(path, json={"title": "Новое название"}).status_code == 200
    assert api.get("/sessions", params={"client_id": records["client"]["id"]}).json()[0]["id"] == record["id"]
    assert api.delete(path).status_code == 204


@pytest.mark.parametrize("start", ["2026-12-01T09:30:00+05:00", "2026-12-01T10:00:00+05:00", "2026-12-01T10:30:00+05:00"])
def test_booking_overlap(api, booking, start):
    assert api.post("/sessions", json=booking).status_code == 201
    assert api.post("/sessions", json={**booking, "starts_at": start}).status_code == 409


def test_adjacent_booking_allowed(api, booking):
    assert api.post("/sessions", json=booking).status_code == 201
    assert api.post("/sessions", json={**booking, "starts_at": "2026-12-01T11:00:00+05:00"}).status_code == 201


def test_booking_requires_membership_and_valid_duration(api, booking):
    assert api.post("/sessions", json={**booking, "starts_at": "2030-12-01T10:00:00Z"}).status_code == 409
    for duration in (14, 181, 30.5):
        assert api.post("/sessions", json={**booking, "duration_minutes": duration}).status_code == 422


def test_membership_change_cannot_orphan_booking(api, records, booking):
    assert api.post("/sessions", json=booking).status_code == 201
    path = f"/memberships/{records['membership']['id']}"
    assert api.patch(path, json={"end_date": "2026-06-01"}).status_code == 409
    assert api.delete(path).status_code == 409


def test_concurrent_bookings_are_serialized(api, booking):
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: api.post("/sessions", json=booking).status_code, range(2)))
    assert sorted(results) == [201, 409]
    assert len(api.get("/sessions").json()) == 1


def test_viewer_role_cannot_write(api, records):
    api.headers["Authorization"] = f"Bearer {api.viewer_token}"
    assert api.get("/clients").status_code == 200
    assert api.get("/auth/me").json()["role"] == "viewer"
    assert api.post("/clients", json={"name": "Nobody", "email": "nobody@example.com", "phone": "+77000000000"}).status_code == 403
    assert api.delete(f"/clients/{records['client']['id']}").status_code == 403


def test_login_logout_and_private_fields(api):
    result = api.post("/auth/login", json={"username": "admin", "password": TEST_PASSWORD})
    assert result.status_code == 200
    assert "password" not in result.text and "hash" not in result.text
    api.headers["Authorization"] = f"Bearer {result.json()['access_token']}"
    assert api.post("/auth/logout").status_code == 204
    assert api.get("/auth/me").status_code == 401


@pytest.mark.parametrize("payload", [{"username": "admin", "password": ""}, {"username": "admin", "password": "x" * 129}, {"username": "a", "password": "x"}])
def test_invalid_login_body_does_not_echo_password(api, payload):
    result = api.post("/auth/login", json=payload)
    assert result.status_code == 422
    assert "input" not in result.json()


def test_bad_login_and_lockout(api):
    for _ in range(5):
        assert api.post("/auth/login", json={"username": "admin", "password": "incorrect"}).status_code == 401
    assert api.post("/auth/login", json={"username": "admin", "password": TEST_PASSWORD}).status_code == 429


def test_unknown_user(api):
    assert api.post("/auth/login", json={"username": "absent", "password": TEST_PASSWORD}).status_code == 401


def test_expired_token(api):
    with Session(db.engine) as session:
        for token in session.exec(select(AccessToken)).all():
            token.expires_at = now() - timedelta(seconds=1)
            session.add(token)
        session.commit()
    assert api.get("/clients").status_code == 401


def test_password_change_revokes_all_tokens(api):
    assert api.post("/auth/password", json={"current_password": "bad", "new_password": "Another-test-password-2026"}).status_code == 401
    assert api.post("/auth/password", json={"current_password": TEST_PASSWORD, "new_password": "short"}).status_code == 422
    assert api.post("/auth/password", json={"current_password": TEST_PASSWORD, "new_password": "Another-test-password-2026"}).status_code == 204
    assert api.get("/auth/me").status_code == 401
    assert api.post("/auth/login", json={"username": "admin", "password": "Another-test-password-2026"}).status_code == 200


def test_database_transaction_rollback(api, records):
    with Session(db.engine) as session:
        session.add(Client(name="Rollback", email="rollback@example.com", phone="+77000000000"))
        session.add(Membership(client_id=99999, plan="Invalid FK", start_date=date(2026, 1, 1), end_date=date(2027, 1, 1), price=0))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        assert session.exec(select(Client).where(Client.email == "rollback@example.com")).first() is None


def test_stats_and_headers(api, records):
    response = api.get("/stats")
    assert response.json()["clients"] == 1 and response.json()["trainers"] == 1
    assert response.json()["total_membership_value"] == 25000
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"


def test_malformed_json(api):
    result = api.post("/clients", content="{broken", headers={"Content-Type": "application/json"})
    assert result.status_code == 422
