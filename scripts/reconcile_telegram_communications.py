"""Preview or suppress Telegram backlog after disabling the communications switch.

Run a preview first. Stop the worker and allow in-flight sends to finish before
using --apply. This command never sends messages and never touches sent notices.
"""

from __future__ import annotations

import argparse
import json

from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.infrastructure.db.session import SessionLocal
from backend.app.infrastructure.repositories.confirmations import ConfirmationRequestRepository
from backend.app.infrastructure.repositories.notifications import NotificationRepository


def reconcile(session: Session, *, apply: bool = False) -> dict[str, int]:
    if settings.feature_telegram_communications:
        raise RuntimeError("Set FEATURE_TELEGRAM_COMMUNICATIONS=false before reconciliation")

    notices = NotificationRepository(session)
    confirmations = ConfirmationRequestRepository(session)
    counts = {
        "notices": notices.count_unsent(),
        "confirmations": confirmations.count_open_automated(),
    }
    if apply:
        try:
            notices.suppress_unsent()
            confirmations.suppress_open_automated()
            session.commit()
        except Exception:
            session.rollback()
            raise
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply", action="store_true", help="Commit suppression; default is preview only"
    )
    args = parser.parse_args()
    with SessionLocal() as session:
        counts = reconcile(session, apply=args.apply)
    print(json.dumps({"mode": "applied" if args.apply else "preview", **counts}))


if __name__ == "__main__":
    main()
