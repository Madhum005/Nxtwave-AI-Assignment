"""Embedding helpers backed by OpenAI embeddings."""

import hashlib
import os

import numpy as np
from openai import AsyncOpenAI
from sqlalchemy.orm import Session

from app.config import OPENAI_API_KEY
from app.models import Agent

_embedding_cache: dict[str, list[float]] = {}
_client: AsyncOpenAI | None = None


async def embed_text(text: str) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if digest in _embedding_cache:
        return _embedding_cache[digest]
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=OPENAI_API_KEY, base_url=os.getenv("OPENAI_BASE_URL"))
    response = await _client.embeddings.create(model="gemini-embedding-001", input=text)
    embedding = response.data[0].embedding
    _embedding_cache[digest] = embedding
    return embedding


def cosine_similarity(a: list[float], b: list[float]) -> float:
    a_vector = np.asarray(a, dtype=float)
    b_vector = np.asarray(b, dtype=float)
    denominator = np.linalg.norm(a_vector) * np.linalg.norm(b_vector)
    if denominator == 0:
        return 0.0
    return float(np.dot(a_vector, b_vector) / denominator)


async def ensure_agent_embedding(agent: Agent, db: Session) -> list[float]:
    if agent.interest_embedding is None:
        agent.interest_embedding = await embed_text(agent.interest_text)
        db.add(agent)
        db.commit()
        db.refresh(agent)
    return agent.interest_embedding
