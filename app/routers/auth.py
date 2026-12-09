import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlmodel import Session, select

from app.database.db import get_session, write_lock
from app.database.models import AccessToken, User
from app.schemas import Login, PasswordChange
from app.security import bearer, current_user, hash_password, issue_token, now, token_digest, verify_password

router = APIRouter(prefix="/auth", tags=["Авторизация"])
DUMMY_HASH = hash_password(secrets.token_urlsafe(32))


@router.post("/login")
def login(payload: Login, session: Session = Depends(get_session)):
    write_lock(session)
    user = session.exec(select(User).where(User.username == payload.username)).first()
    if user and user.locked_until and user.locked_until > now():
        raise HTTPException(429, "Слишком много попыток. Подождите минуту.", headers={"Retry-After": "60"})
    valid = verify_password(payload.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not valid:
        if user:
            if user.locked_until and user.locked_until <= now():
                user.failed_attempts = 0
            user.failed_attempts += 1
            if user.failed_attempts >= 5:
                user.locked_until = now() + timedelta(minutes=1)
            session.add(user)
            session.commit()
        raise HTTPException(401, "Неверный логин или пароль")
    user.failed_attempts = 0
    user.locked_until = None
    session.add(user)
    # Expired sessions are removed on successful authentication.
    for expired in session.exec(select(AccessToken).where(AccessToken.expires_at <= now())).all():
        session.delete(expired)
    # "bearer" is the standard scheme name, not a password.
    return {"access_token": issue_token(session, user), "token_type": "bearer", "expires_in": 28800,  # nosec B105
            "user": {"username": user.username, "role": user.role}}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"username": user.username, "role": user.role}


@router.post("/logout", status_code=204)
def logout(user: User = Depends(current_user), credentials=Depends(bearer), session: Session = Depends(get_session)):
    write_lock(session)
    token = session.get(AccessToken, token_digest(credentials.credentials))
    if token:
        session.delete(token)
        session.commit()
    return Response(status_code=204)


@router.post("/password", status_code=204)
def password(payload: PasswordChange, user: User = Depends(current_user), session: Session = Depends(get_session)):
    write_lock(session)
    stored = session.get(User, user.id)
    if not verify_password(payload.current_password, stored.password_hash):
        raise HTTPException(401, "Текущий пароль неверен")
    stored.password_hash = hash_password(payload.new_password)
    session.add(stored)
    for token in session.exec(select(AccessToken).where(AccessToken.user_id == user.id)).all():
        session.delete(token)
    session.commit()
    return Response(status_code=204)
