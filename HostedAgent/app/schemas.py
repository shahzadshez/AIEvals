from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class PurchaseItem(BaseModel):
    name: str = Field(description="Name of a purchased item")


class Answer(BaseModel):
    answer: str = Field(description="The response to the user's message")
    conversation: bool = Field(description="Whether another user reply is needed")


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = Field(default=None, min_length=1, max_length=128)


class ToolCall(BaseModel):
    name: str
    args: dict[str, object]
    result: object | None = None


class ChatResponse(BaseModel):
    answer: str
    conversation_status: Literal["in_progress", "completed"]
    request_id: str
    conversation_id: str
    tool_calls: list[ToolCall]
