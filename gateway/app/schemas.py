from pydantic import BaseModel, Field


class SummarizeRequest(BaseModel):
    text: str = Field(min_length=20, description="Input text to summarize.")
    style: str = Field(default="bullet", description="bullet or paragraph")
    max_tokens: int = Field(default=160, ge=32, le=512)


class SummarizeResponse(BaseModel):
    summary: str
    model: str
