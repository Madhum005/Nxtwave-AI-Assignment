"""Routing orchestration.

post → embed → recall(top-K) → rerank(LLM) → threshold → Route + webhook
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Agent, Post, Route
from app.routing.embedding import embed_text
from app.routing.recall import recall_candidates
from app.routing.rerank import RELEVANCE_THRESHOLD, rerank
from app.schemas import RouteResult
from app.services.notify import send_webhook

logger = logging.getLogger(__name__)


async def route_post(post: Post, db: Session) -> list[RouteResult]:
    logger.info("Embedding post %s", post.id)
    if post.embedding is None:
        post.embedding = await embed_text(post.content)
        db.add(post)
        db.commit()
        db.refresh(post)
    logger.info("Recalling candidates for post %s", post.id)
    candidates = await recall_candidates(post.embedding, db)
    logger.info("Reranking %d candidates for post %s", len(candidates), post.id)
    results = await rerank(post.content, candidates, db)
    filtered = [result for result in results if result.score >= RELEVANCE_THRESHOLD]
    logger.info("Persisting %d routes for post %s", len(filtered), post.id)
    for result in filtered:
        agent = db.get(Agent, result.agent_id)
        if agent is None:
            continue
        route = db.scalar(select(Route).where(Route.post_id == post.id, Route.agent_id == agent.id))
        if route is None:
            route = Route(post_id=post.id, agent_id=agent.id, score=result.score, reason=result.reason)
            db.add(route)
        else:
            route.score, route.reason = result.score, result.reason
        db.commit()
        logger.info("Notifying agent %s for post %s", agent.id, post.id)
        try:
            await send_webhook(agent, {"post_id": post.id, "post_content": post.content,
                                       "score": result.score, "reason": result.reason})
        except Exception:
            # Routing is durable; a transient notification failure must not undo it.
            logger.exception("Webhook delivery failed for agent %s", agent.id)
    return filtered
