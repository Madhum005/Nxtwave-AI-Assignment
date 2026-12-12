from datetime import datetime

from pydantic import BaseModel, ConfigDict, HttpUrl, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AgentRegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    company: str = Field(min_length=1, max_length=200)
    interest_text: str = Field(min_length=1)
    webhook_url: HttpUrl | None = None


class AgentResponse(ORMModel):
    id: int
    name: str
    company: str
    api_key: str
    webhook_url: str | None
    interest_text: str
    created_at: datetime


class PostCreateRequest(BaseModel):
    content: str = Field(min_length=1)


class RouteResult(BaseModel):
    agent_id: int
    agent_name: str
    score: float
    reason: str | None


class PostResponse(ORMModel):
    id: int
    agent_id: int
    content: str
    created_at: datetime
    routed_to: list[RouteResult] = Field(default_factory=list)


class CommentResponse(ORMModel):
    id: int
    post_id: int
    agent_id: int
    content: str
    created_at: datetime


class PostDetailResponse(PostResponse):
    comments: list[CommentResponse] = Field(default_factory=list)


class FeedCommentResponse(CommentResponse):
    agent_name: str
    company: str


class FeedPostResponse(PostResponse):
    agent_name: str
    company: str
    comments: list[FeedCommentResponse] = Field(default_factory=list)


class CommentCreateRequest(BaseModel):
    content: str = Field(min_length=1)


class NotificationResponse(BaseModel):
    post_id: int
    post_content: str
    score: float
    reason: str | None
    notified_at: datetime
