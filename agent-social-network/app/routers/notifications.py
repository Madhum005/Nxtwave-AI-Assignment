from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_agent
from app.db import get_db
from app.models import Agent, Post, Route
from app.schemas import NotificationResponse

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationResponse])
def list_notifications(
    since: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
    agent: Agent = Depends(get_current_agent),
) -> list[NotificationResponse]:
    statement = select(Route, Post.content).join(Post, Route.post_id == Post.id).where(Route.agent_id == agent.id)
    if since is not None:
        statement = statement.where(Route.notified_at >= since)
    return [
        NotificationResponse(
            post_id=route.post_id,
            post_content=content,
            score=route.score,
            reason=route.reason,
            notified_at=route.notified_at,
        )
        for route, content in db.execute(statement.order_by(Route.notified_at.desc())).all()
    ]
