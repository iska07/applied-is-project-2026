import os
from contextlib import asynccontextmanager
from datetime import timedelta
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, text
from sqlmodel import Session, select
from app.database import db
from app.database.models import Client, Membership, Trainer, TrainingSession, User
from app.routers import auth, resources
from app.security import current_user, now


@asynccontextmanager
async def lifespan(app):
    db.create_db()
    if os.getenv("AUTO_SEED", "0") == "1":
        from app.seed import seed
        seed(os.getenv("SEED_DEMO", "1") == "1")
    yield


app = FastAPI(title="FORMA • Fitness Center API", version="1.0.0",
    description="Учебная ИС фитнес-центра. Жалгасов Искандер, Ис24А1. Войдите через /auth/login и передайте Bearer token.", lifespan=lifespan)
app.add_middleware(CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080").split(","),
    allow_credentials=False, allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detail": "Проверьте формат и обязательные поля",
        "fields": [".".join(map(str, error["loc"][1:])) for error in exc.errors()]})


@app.get("/", tags=["Система"])
def home():
    return {"message": "Fitness Center API", "version": "1.0.0", "docs": "/docs"}


@app.get("/health", tags=["Система"])
def health(session: Session = Depends(db.get_session)):
    session.exec(text("SELECT 1"))
    return {"status": "broken-for-lab8-demo"}


@app.get("/stats", tags=["Система"])
def stats(user: User = Depends(current_user), session: Session = Depends(db.get_session)):
    today = (now() + timedelta(hours=5)).date()
    return {
        "clients": session.exec(select(func.count()).select_from(Client)).one(),
        "trainers": session.exec(select(func.count()).select_from(Trainer)).one(),
        "active_memberships": session.exec(select(func.count()).select_from(Membership).where(Membership.start_date <= today, Membership.end_date >= today)).one(),
        "upcoming_sessions": session.exec(select(func.count()).select_from(TrainingSession).where(TrainingSession.starts_at >= now())).one(),
        "total_membership_value": session.exec(select(func.coalesce(func.sum(Membership.price), 0))).one(),
    }


app.include_router(auth.router)
app.include_router(resources.router)
