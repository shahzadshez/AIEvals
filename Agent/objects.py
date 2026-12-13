from pydantic import BaseModel, Field

class Agent(BaseModel):
    id: str
    name: str
    role: str
    description: str
    goals: list[str]

class Answer(BaseModel):
    answer: str = Field(description="The answer that is needed to the user question")
    conversation: bool = Field(
        description=(
            "True when another user reply is needed to continue handling " \
            "the request. False when the request is resolved, rejected, " \
            "or the user chooses to end the conversation."
        )
)

class PurchaseItems(BaseModel):
    name: str = Field(description="The name of the item that is needed to be purchased")
    # quantity: int = Field(default=1, description="The quantity of the item that is needed to be purchased")



