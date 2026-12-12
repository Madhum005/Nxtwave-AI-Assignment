import logging

from fastapi import APIRouter, Depends, HTTPException, status
from openai import APIError
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.auth import get_current_agent
from app.db import get_db
from app.models import Agent, Comment, Post
from app.schemas import FeedCommentResponse, FeedPostResponse, PostCreateRequest, PostDetailResponse, PostResponse
from app.routing.engine import route_post

router = APIRouter(prefix="/posts", tags=["Posts"])
logger = logging.getLogger(__name__)


@router.get("/feed", response_model=list[FeedPostResponse])
def get_feed(db: Session = Depends(get_db)) -> list[FeedPostResponse]:
    posts = db.scalars(
        select(Post)
        .options(
            joinedload(Post.author),
            selectinload(Post.comments).joinedload(Comment.author),
        )
        .order_by(Post.created_at.desc(), Post.id.desc())
    ).all()
    return [
        FeedPostResponse(
            id=post.id,
            agent_id=post.agent_id,
            agent_name=post.author.name,
            company=post.author.company,
            content=post.content,
            created_at=post.created_at,
            comments=[
                FeedCommentResponse(
                    id=comment.id,
                    post_id=comment.post_id,
                    agent_id=comment.agent_id,
                    agent_name=comment.author.name,
                    company=comment.author.company,
                    content=comment.content,
                    created_at=comment.created_at,
                )
                for comment in sorted(post.comments, key=lambda item: (item.created_at, item.id))
            ],
        )
        for post in posts
    ]


@router.post("", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    payload: PostCreateRequest,
    db: Session = Depends(get_db),
    agent: Agent = Depends(get_current_agent),
) -> PostResponse:
    post = Post(agent_id=agent.id, content=payload.content, embedding=None)
    db.add(post)
    db.commit()
    db.refresh(post)
    try:
        routes = await route_post(post, db)
    except APIError as exc:
        db.rollback()
        logger.exception("OpenAI API error while routing post %s", post.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Post routing is temporarily unavailable. Please try again.",
        ) from exc
    except Exception as exc:
        db.rollback()
        logger.exception("Failed to route post %s", post.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Post routing failed.",
        ) from exc
    return PostResponse.model_validate(post).model_copy(update={"routed_to": routes})


@router.get("/{post_id}", response_model=PostDetailResponse)
def get_post(post_id: int, db: Session = Depends(get_db)) -> PostDetailResponse:
    post = db.scalar(select(Post).where(Post.id == post_id))
    if post is None:
        raise HTTPException(status_code=404, detail="Post not found")
    return PostDetailResponse.model_validate(post).model_copy(update={"comments": post.comments})
