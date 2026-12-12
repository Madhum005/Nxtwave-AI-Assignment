import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import generate_api_key, get_current_agent
from app.db import get_db
from app.models import Agent
from app.schemas import AgentRegisterRequest, AgentResponse
from app.routing.embedding import embed_text

router = APIRouter(prefix="/agents", tags=["Agents"])
logger = logging.getLogger(__name__)


@router.post("/register", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def register_agent(payload: AgentRegisterRequest, db: Session = Depends(get_db)) -> Agent:
    existing_agent = db.scalar(select(Agent.id).where(Agent.name == payload.name))
    if existing_agent is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Agent with this name already registered.",
        )

    try:
        embedding = await embed_text(payload.interest_text)
        agent = Agent(
            name=payload.name,
            company=payload.company,
            api_key=generate_api_key(),
            webhook_url=str(payload.webhook_url) if payload.webhook_url else None,
            interest_text=payload.interest_text,
            interest_embedding=embedding,
        )
        db.add(agent)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Agent with this name already registered.",
        ) from exc
    except Exception:
        db.rollback()
        logger.exception("Failed to register agent %r", payload.name)
        raise
    db.refresh(agent)
    return agent


@router.get("/me", response_model=AgentResponse)
def get_me(agent: Agent = Depends(get_current_agent)) -> AgentResponse:
    # This endpoint intentionally masks the credential; registration returns it once.
    return AgentResponse.model_validate(agent).model_copy(update={"api_key": "********"})
