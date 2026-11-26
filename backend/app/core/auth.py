import os
import uuid
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from backend.app.models.database import User, session

hasher = PasswordHasher()


def key():
    value = os.environ.get("JWT_SECRET", "")
    if len(value) < 32:
        raise RuntimeError("JWT_SECRET doit contenir au moins 32 caractères")
    return value


def tokens(user):
    def issue(kind, minutes):
        return jwt.encode(
            dict(
                sub=str(user.id),
                typ=kind,
                jti=uuid.uuid4().hex,
                exp=datetime.now(timezone.utc) + timedelta(minutes=minutes),
            ),
            key(),
            algorithm="HS256",
        )

    return dict(
        access_token=issue("access", 15),
        refresh_token=issue("refresh", 10080),
        token_type="bearer",
    )


def decode(token, kind, db):
    try:
        data = jwt.decode(
            token,
            key(),
            algorithms=["HS256"],
            options={"require": ["sub", "exp", "typ"]},
        )
        user = db.get(User, int(data["sub"]))
        if user and data["typ"] == kind:
            return user
    except (ValueError, jwt.InvalidTokenError):
        pass
    raise HTTPException(401, "Session invalide")


def current(
    auth: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False)),
    db=Depends(session),
):
    if auth is None:
        raise HTTPException(
            401, "Authentification requise", headers={"WWW-Authenticate": "Bearer"}
        )
    return decode(auth.credentials, "access", db)


def operator(user=Depends(current)):
    if user.role != "operator":
        raise HTTPException(403, "Droits opérateur requis")
    return user
