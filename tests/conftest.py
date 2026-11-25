import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session
from app.database import db
from app.database.models import User
from app.main import app
from app.security import hash_password, issue_token

TEST_PASSWORD = "A-test-only-password-2026"


@pytest.fixture(scope="session")
def password_hash():
    return hash_password(TEST_PASSWORD)


@pytest.fixture
def api(tmp_path, monkeypatch, password_hash):
    engine = db.make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setenv("AUTO_SEED", "0")
    with TestClient(app) as client:
        with Session(engine) as session:
            admin = User(username="admin", password_hash=password_hash, role="admin")
            viewer = User(username="viewer", password_hash=password_hash, role="viewer")
            session.add_all([admin, viewer])
            session.commit()
            client.headers["Authorization"] = f"Bearer {issue_token(session, admin)}"
            client.viewer_token = issue_token(session, viewer)
        yield client
    engine.dispose()


@pytest.fixture
def records(api):
    client = api.post("/clients", json={"name": "Тестовый Клиент", "email": "client@example.com", "phone": "+77000000001"}).json()
    trainer = api.post("/trainers", json={"name": "Тестовый Тренер", "email": "coach@example.com", "specialty": "Силовые"}).json()
    membership = api.post("/memberships", json={"client_id": client["id"], "plan": "Полный доступ", "start_date": "2026-01-01", "end_date": "2027-12-31", "price": 25000}).json()
    return {"client": client, "trainer": trainer, "membership": membership}


@pytest.fixture
def booking(records):
    return {"client_id": records["client"]["id"], "trainer_id": records["trainer"]["id"], "title": "Персональная тренировка",
        "starts_at": "2026-12-01T10:00:00+05:00", "duration_minutes": 60}
