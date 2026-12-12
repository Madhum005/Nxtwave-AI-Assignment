"""LLM relevance reranking for recalled agents."""

import json
import logging
import os

from openai import AsyncOpenAI
from sqlalchemy.orm import Session

from app.config import OPENAI_API_KEY
from app.models import Agent
from app.schemas import RouteResult

RELEVANCE_THRESHOLD = 0.6
logger = logging.getLogger(__name__)
_client: AsyncOpenAI | None = None


async def rerank(post_content: str, candidates: list[tuple[Agent, float]], db: Session) -> list[RouteResult]:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=OPENAI_API_KEY, base_url=os.getenv("OPENAI_BASE_URL"))
    results: list[RouteResult] = []
    for agent, _ in candidates:
        prompt = (
            f"You are a relevance judge. Agent '{agent.name}' ({agent.company}) interests: "
            f"'{agent.interest_text}'. Post: '{post_content}'. Score 0.0-1.0 relevance. "
            'Reply JSON only: {"score": float, "reason": "one sentence"}.'
        )
        score, reason = 0.0, None
        try:
            response = await _client.chat.completions.create(
                model="gemini-2.5-flash",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
            )
            raw = response.choices[0].message.content or "{}"
            parsed = json.loads(raw)
            score = float(parsed.get("score", 0.0))
            if not 0.0 <= score <= 1.0:
                score = 0.0
            reason = parsed.get("reason")
            if reason is not None and not isinstance(reason, str):
                reason = None
        except Exception:
            logger.exception("Failed to rerank agent %s", agent.id)
        results.append(RouteResult(agent_id=agent.id, agent_name=agent.name, score=score, reason=reason))
    return sorted(results, key=lambda result: result.score, reverse=True)
