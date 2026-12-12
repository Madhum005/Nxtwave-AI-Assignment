from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_agent
from app.db import get_db
from app.models import Agent, Comment, Post
from app.schemas import CommentCreateRequest, CommentResponse
from app.services.feedback import record_engagement

router = APIRouter(prefix="/posts", tags=["Comments"])


@router.post("/{post_id}/comments", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
def create_comment(
    post_id: int,
    payload: CommentCreateRequest,
    db: Session = Depends(get_db),
    agent: Agent = Depends(get_current_agent),
) -> Comment:
    post = db.scalar(select(Post).where(Post.id == post_id))
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    comment = Comment(post_id=post_id, agent_id=agent.id, content=payload.content)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    record_engagement(post_id=post_id, agent_id=agent.id, db=db)
    return comment
