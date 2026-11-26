from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from pydantic import Field
from backend.app.core.auth import current, hasher
from backend.app.schemas.forms import Login, Form
from backend.app.models.database import Organization, User, AuditLog, session

router = APIRouter(prefix="/api/v1")


class Name(Form):
    name: str = Field(min_length=1, max_length=160)


class Invitation(Login):
    password: str = Field(min_length=10, max_length=128)


def manager(u=Depends(current)):
    if u.role not in {"owner", "operator"}:
        raise HTTPException(403, "Responsable requis")
    return u


@router.patch("/organization")
def rename(f: Name, u=Depends(manager), db=Depends(session)):
    db.get(Organization, u.organization_id).name = f.name
    db.add(
        AuditLog(
            organization_id=u.organization_id,
            payload={"action": "organization.rename", "user_id": u.id},
        )
    )
    db.commit()
    return f.model_dump()


@router.post("/users", status_code=201)
def add_user(f: Invitation, u=Depends(manager), db=Depends(session)):
    db.add(
        User(
            email=f.email.lower(),
            password_hash=hasher.hash(f.password),
            organization_id=u.organization_id,
            role="member",
        )
    )
    db.add(
        AuditLog(
            organization_id=u.organization_id,
            payload={"action": "user.create", "user_id": u.id},
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Adresse indisponible")
    return {"email": f.email.lower(), "role": "member"}
