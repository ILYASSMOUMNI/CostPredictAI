"""Grant operator to an existing local account from a trusted admin shell."""

import argparse
from sqlalchemy import select
from backend.app.models.database import Session, User, AuditLog

if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("email")
    cli.add_argument("--revoke", action="store_true")
    args = cli.parse_args()
    with Session() as db:
        user = db.scalar(select(User).where(User.email == args.email.lower()))
        if not user:
            cli.error("Compte introuvable")
        user.role = "owner" if args.revoke else "operator"
        db.add(
            AuditLog(
                organization_id=user.organization_id,
                payload=dict(
                    action="operator.revoke" if args.revoke else "operator.grant",
                    user_id=user.id,
                ),
            )
        )
        db.commit()
