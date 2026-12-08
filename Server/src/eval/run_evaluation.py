import json
from datetime import datetime
from pathlib import Path

from src.rag.Retrieval.retrieve import hybrid_search, keyword_search, similarity_search


EVAL_DIR = Path(__file__).parent
DATASET_PATH = EVAL_DIR / "golden_dataset.json"
REPORT_PATH = EVAL_DIR / "evaluation_results.md"
K = 5


def load_golden_dataset():
    with DATASET_PATH.open(encoding="utf-8") as dataset_file:
        return json.load(dataset_file)


def is_relevant(document, expected_sources):
    return any(
        document.metadata.get("document_id") == source["document_id"]
        and document.metadata.get("page") == source["page"]
        for source in expected_sources
    )


def score_documents(documents, expected_sources, k=K):
    top_documents = documents[:k]
    relevant = [is_relevant(document, expected_sources) for document in top_documents]
    first_rank = next((index + 1 for index, hit in enumerate(relevant) if hit), None)

    return {
        "recall_at_k": float(first_rank is not None),
        "mrr": 1 / first_rank if first_rank else 0.0,
        "context_precision_at_k": sum(relevant) / len(top_documents) if top_documents else 0.0,
        "first_relevant_rank": first_rank or "-",
    }


def format_report(results, examples_count):
    lines = [
        "# Retrieval evaluation results",
        "",
        f"Generated: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"Golden questions: {examples_count}",
        f"K: {K}",
        "",
        "| Retriever | Recall@5 | MRR | Context precision@5 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, scores in results.items():
        lines.append(
            f"| {name} | {scores['recall_at_k']:.3f} | {scores['mrr']:.3f} | "
            f"{scores['context_precision_at_k']:.3f} |"
        )
    lines.extend([
        "",
        "## Per-question first relevant rank",
        "",
        "| Question ID | Similarity | Keyword | Hybrid |",
        "| --- | ---: | ---: | ---: |",
    ])
    question_ids = list(results["similarity"]["per_question"])
    for question_id in question_ids:
        lines.append(
            f"| {question_id} | {results['similarity']['per_question'][question_id]} | "
            f"{results['keyword']['per_question'][question_id]} | "
            f"{results['hybrid']['per_question'][question_id]} |"
        )
    lines.extend([
        "",
        "A relevant chunk has the expected `document_id` and original PDF `page`. "
        "The evaluator deliberately does not use an LLM so the results measure retrieval only.",
        "",
    ])
    return "\n".join(lines)


def run_evaluation():
    retrievers = {
        "similarity": similarity_search,
        "keyword": keyword_search,
        "hybrid": hybrid_search,
    }
    examples = load_golden_dataset()
    results = {}

    for name, retrieve in retrievers.items():
        scores = []
        per_question = {}
        for example in examples:
            documents = retrieve(example["question"], example["document_type"])
            score = score_documents(documents, example["expected_sources"])
            scores.append(score)
            per_question[example["id"]] = score["first_relevant_rank"]
        results[name] = {
            "recall_at_k": sum(score["recall_at_k"] for score in scores) / len(scores),
            "mrr": sum(score["mrr"] for score in scores) / len(scores),
            "context_precision_at_k": (
                sum(score["context_precision_at_k"] for score in scores) / len(scores)
            ),
            "per_question": per_question,
        }

    REPORT_PATH.write_text(format_report(results, len(examples)), encoding="utf-8")
    return results


if __name__ == "__main__":
    run_evaluation()
    print(f"Evaluation complete. Report written to {REPORT_PATH}")
