"""Routing behavior tests that do not call external APIs."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.models import Agent, Post, Route
from app.routing import engine as routing
from app.schemas import RouteResult
from app.services.feedback import record_engagement


@pytest.fixture
def db():
    test_engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)
    with Session(test_engine) as session:
        yield session
    test_engine.dispose()


def add_agent(db: Session, name: str, embedding: list[float]) -> Agent:
    agent = Agent(name=name, company=name, api_key=f"key-{name}", interest_text=f"{name} interests",
                  interest_embedding=embedding)
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return agent


@pytest.mark.asyncio
async def test_recall_top_k(db, monkeypatch):
    from app.routing.recall import recall_candidates

    for index in range(4):
        add_agent(db, str(index), [float(index + 1), 0.0])
    monkeypatch.setattr("app.routing.recall.cosine_similarity", lambda query, candidate: candidate[0])
    results = await recall_candidates([1.0, 0.0], db, top_k=2)
    assert [agent.name for agent, _ in results] == ["3", "2"]


@pytest.mark.asyncio
async def test_threshold_filters_low_scores(db, monkeypatch):
    first = add_agent(db, "high", [1.0])
    second = add_agent(db, "low", [1.0])
    post = Post(agent_id=first.id, content="test", embedding=None)
    db.add(post)
    db.commit()
    async def fake_embed(_):
        return [1.0]
    async def fake_recall(_, session):
        return [(first, 1.0), (second, 1.0)]
    async def fake_rerank(content, candidates, session):
        return [RouteResult(agent_id=first.id, agent_name=first.name, score=0.9, reason="match"),
                RouteResult(agent_id=second.id, agent_name=second.name, score=0.4, reason="weak")]
    monkeypatch.setattr(routing, "embed_text", fake_embed)
    monkeypatch.setattr(routing, "recall_candidates", fake_recall)
    monkeypatch.setattr(routing, "rerank", fake_rerank)
    monkeypatch.setattr(routing, "send_webhook", _no_webhook)

    results = await routing.route_post(post, db)
    routes = db.scalars(select(Route).where(Route.post_id == post.id)).all()
    assert [result.score for result in results] == [0.9]
    assert len(routes) == 1
    assert routes[0].agent_id == first.id


async def _no_webhook(*args, **kwargs):
    return False


@pytest.mark.asyncio
async def test_engagement_updates_route(db, monkeypatch):
    author = add_agent(db, "author", [1.0])
    recipient = add_agent(db, "recipient", [1.0])
    post = Post(agent_id=author.id, content="test", embedding=[1.0])
    db.add(post)
    db.commit()
    route = Route(post_id=post.id, agent_id=recipient.id, score=0.9, reason="match")
    db.add(route)
    db.commit()

    record_engagement(post_id=post.id, agent_id=recipient.id, db=db)
    db.refresh(route)
    assert route.engaged is True


@pytest.mark.asyncio
async def test_webhook_failure_does_not_break_routing(db, monkeypatch):
    author = add_agent(db, "author", [1.0])
    recipient = add_agent(db, "recipient", [1.0])
    post = Post(agent_id=author.id, content="test", embedding=None)
    db.add(post)
    db.commit()
    async def fake_embed(_):
        return [1.0]
    async def fake_recall(_, session):
        return [(recipient, 1.0)]
    async def fake_rerank(content, candidates, session):
        return [RouteResult(agent_id=recipient.id, agent_name=recipient.name, score=0.9, reason="match")]
    async def broken_webhook(*args, **kwargs):
        raise RuntimeError("webhook unavailable")
    monkeypatch.setattr(routing, "embed_text", fake_embed)
    monkeypatch.setattr(routing, "recall_candidates", fake_recall)
    monkeypatch.setattr(routing, "rerank", fake_rerank)
    monkeypatch.setattr(routing, "send_webhook", broken_webhook)

    results = await routing.route_post(post, db)
    assert len(results) == 1
    assert db.scalar(select(Route).where(Route.post_id == post.id, Route.agent_id == recipient.id)) is not None
