import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from app.database import db
from app.database.models import AccessToken, User

bearer = HTTPBearer(auto_error=False)
ITERATIONS = 600_000


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    _, iterations, salt, expected = encoded.split("$")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations))
    return hmac.compare_digest(digest.hex(), expected)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def issue_token(session: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    session.add(AccessToken(digest=token_digest(token), user_id=user.id, expires_at=now() + timedelta(hours=8)))
    session.commit()
    return token


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    error = HTTPException(401, "Войдите в систему", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise error
    # Independent, short read transaction: no upgrade from a SQLite read lock.
    with Session(db.engine) as session:
        token = session.get(AccessToken, token_digest(credentials.credentials))
        if token is None or token.expires_at <= now():
            raise error
        user = session.get(User, token.user_id)
        if user is None:
            raise error
        session.expunge(user)
        return user


def admin_user(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Изменять данные может только администратор")
    return user
