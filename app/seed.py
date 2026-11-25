"""Idempotent demo initialization; passwords come from the environment."""
import os
from datetime import date, datetime, time, timedelta
from sqlmodel import Session, select
from app.database import db
from app.database.models import Client, Membership, Trainer, TrainingSession, User
from app.security import hash_password


def seed(with_demo=True):
    db.create_db()
    with Session(db.engine) as session:
        db.write_lock(session)
        for username, role, variable in [("admin", "admin", "ADMIN_PASSWORD"), ("viewer", "viewer", "VIEWER_PASSWORD")]:
            if session.exec(select(User).where(User.username == username)).first() is None:
                password = os.getenv(variable, "")
                if len(password) < 12:
                    if role == "admin":
                        raise ValueError("Set ADMIN_PASSWORD (12+ characters) or run python scripts/bootstrap.py")
                    continue
                session.add(User(username=username, password_hash=hash_password(password), role=role))
        if with_demo and not session.exec(select(Client)).first():
            clients = [Client(name=name, email=f"client{i}@example.com", phone=f"+7700000000{i}") for i, name in enumerate(
                ["Алия Садыкова", "Данияр Омаров", "Мария Ким", "Тимур Ахметов", "Айша Каримова", "Артём Волков"], 1)]
            trainers = [Trainer(name=name, specialty=spec, email=f"trainer{i}@example.com") for i, (name, spec) in enumerate(
                [("Анна Смирнова", "Пилатес и мобильность"), ("Руслан Алиев", "Силовые тренировки"), ("Диана Ли", "Функциональный тренинг")], 1)]
            session.add_all(clients + trainers)
            session.flush()
            for i, client in enumerate(clients):
                session.add(Membership(client_id=client.id, plan="Полный доступ" if i % 2 else "Дневной",
                    start_date=date.today() - timedelta(days=10), end_date=date.today() + timedelta(days=20 + i * 5), price=25000 + i * 2000))
                session.add(TrainingSession(client_id=client.id, trainer_id=trainers[i % 3].id,
                    title=["Силовая тренировка", "Пилатес", "Функциональная тренировка"][i % 3],
                    starts_at=datetime.combine(date.today() + timedelta(days=i // 3), time(5 + i % 3 * 2)), duration_minutes=60))
        session.commit()


if __name__ == "__main__":
    seed(os.getenv("SEED_DEMO", "1") == "1")
    print("Database initialized. Existing data and passwords preserved.")
