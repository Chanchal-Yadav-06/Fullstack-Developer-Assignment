from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="User's name")
    message: str = Field(..., min_length=1, max_length=2000, description="User's message")
    conversation_id: Optional[int] = Field(
        None, description="Existing conversation to continue. Omit to start a new one."
    )


class MessageOut(BaseModel):
    id: int
    sender: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    conversation_id: int
    reply: str
    messages: List[MessageOut]


class HistoryResponse(BaseModel):
    conversation_id: int
    user_name: str
    messages: List[MessageOut]
