from pydantic import BaseModel, Field


class EvaluationCase(BaseModel):
    question: str
    ground_truth: str | None = None


class EvaluationRequest(BaseModel):
    name: str = "manual-evaluation"
    cases: list[EvaluationCase] = Field(default_factory=list)


class EvaluationResponse(BaseModel):
    run_id: str
    name: str
    metrics: dict[str, float | str]
    note: str
