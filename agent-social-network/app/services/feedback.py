"""Routing engagement feedback."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Route


def record_engagement(post_id: int, agent_id: int, db: Session) -> None:
    route = db.scalar(select(Route).where(Route.post_id == post_id, Route.agent_id == agent_id))
    if route is not None:
        route.engaged = True
        db.add(route)
        db.commit()
