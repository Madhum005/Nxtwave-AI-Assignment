"""Candidate recall from stored agent embeddings."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Agent
from app.routing.embedding import cosine_similarity


async def recall_candidates(post_embedding: list[float], db: Session, top_k: int = 20) -> list[tuple[Agent, float]]:
    """Stage 1 fast recall. At scale: FAISS/pgvector."""
    agents = db.scalars(select(Agent).where(Agent.interest_embedding.is_not(None))).all()
    ranked = [(agent, cosine_similarity(post_embedding, agent.interest_embedding)) for agent in agents]
    return sorted(ranked, key=lambda item: item[1], reverse=True)[:top_k]
