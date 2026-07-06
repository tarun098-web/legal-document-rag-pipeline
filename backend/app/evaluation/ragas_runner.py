import json
from uuid import uuid4

from sqlalchemy.orm import Session

from app.agents.rag_graph import LegalRagGraph
from app.db.models import EvaluationRun
from app.schemas.evaluation import EvaluationRequest


class EvaluationRunner:
    def __init__(self) -> None:
        self.graph = LegalRagGraph()

    async def run(self, db: Session, request: EvaluationRequest) -> dict:
        run_id = uuid4().hex
        if not request.cases:
            metrics: dict[str, float | str] = {
                "faithfulness": "not_run",
                "answer_relevance": "not_run",
                "context_precision": "not_run",
            }
            note = "Add evaluation cases with questions and optional ground truths to run evaluation."
        else:
            results: list[dict] = []
            for case in request.cases:
                result = await self.graph.run(db=db, question=case.question, top_k=5)
                results.append(
                    {
                        "question": case.question,
                        "answer": result.answer,
                        "contexts": [source["snippet"] for source in result.retrieved_context],
                        "ground_truth": case.ground_truth or "",
                    }
                )
            metrics, note = _try_ragas_scores(results)

        db.add(EvaluationRun(id=run_id, name=request.name, metrics_json=json.dumps(metrics)))
        db.commit()
        return {"run_id": run_id, "name": request.name, "metrics": metrics, "note": note}


def _try_ragas_scores(results: list[dict]) -> tuple[dict[str, float], str]:
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import answer_relevancy, context_precision, faithfulness

        dataset = Dataset.from_list(results)
        score = evaluate(dataset, metrics=[faithfulness, answer_relevancy, context_precision])
        frame = score.to_pandas()
        metrics = {
            "faithfulness": round(float(frame["faithfulness"].mean()), 3),
            "answer_relevance": round(float(frame["answer_relevancy"].mean()), 3),
            "context_precision": round(float(frame["context_precision"].mean()), 3),
        }
        return metrics, "Formal RAGAS evaluation completed."
    except Exception as exc:
        return (
            _lightweight_scores(results),
            f"RAGAS could not run in this environment, so lightweight retrieval coverage was returned. Reason: {exc}",
        )


def _lightweight_scores(results: list[dict]) -> dict[str, float]:
    if not results:
        return {"faithfulness": 0.0, "answer_relevance": 0.0, "context_precision": 0.0}
    answered = [item for item in results if item["contexts"]]
    coverage = len(answered) / len(results)
    return {
        "faithfulness": round(coverage, 3),
        "answer_relevance": round(coverage, 3),
        "context_precision": round(coverage, 3),
    }
