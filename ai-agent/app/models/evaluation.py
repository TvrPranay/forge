from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Criterion(Strict):
    id: str = Field(max_length=64)
    name: str = Field(max_length=80)
    description: str = Field(default="", max_length=4000)
    instructions: str = Field(default="", max_length=4000)
    max_score: int = Field(ge=1, le=1000)
    weight: str


class SubmittedFile(Strict):
    name: str = Field(max_length=200)
    kind: str = Field(max_length=20)
    size: int = Field(ge=0)
    url: str = Field(max_length=500)


class EvaluationRequest(Strict):
    job_id: str = Field(pattern=r"^[0-9a-fA-F-]{32,36}$")
    callback_url: str = Field(max_length=500)
    rubric: list[Criterion] = Field(min_length=1, max_length=30)
    project: dict[str, str]
    files: list[SubmittedFile] = Field(default_factory=list, max_length=30)


class Accepted(Strict):
    job_id: str
    status: str


# What the model must return. Anything else is rejected.
class Evidence(BaseModel):
    source: str
    quote: str = Field(max_length=600)


class Judgement(BaseModel):
    criterion_id: str
    suggested_score: float | None = None
    explanation: str = ""
    evidence: list[Evidence] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    confidence: str = "low"


class ModelReport(BaseModel):
    criteria: list[Judgement]
    summary: str = ""
