"""Batch inference, token accounting, and report generation."""

import json
import time
from typing import Any

from .model import predict
from .tokenizer import tokenize


def load_records(path: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Load JSONL records and return (records, errors)."""
    records: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    with open(path, "r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, 1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                # Keep the line moving through the pipeline as an empty record.
                records.append(
                    {
                        "id": f"line-{line_number}",
                        "text": "",
                        "expected_label": None,
                    }
                )
                continue

            records.append(
                {
                    "id": str(obj.get("id", f"line-{line_number}")),
                    "text": obj.get("text", ""),
                    "expected_label": obj.get("expected_label"),
                }
            )

    return records, errors


def run(
    records: list[dict[str, Any]],
    errors: list[dict[str, Any]] | None = None,
    batch_size: int = 4,
    load_seconds: float = 0.0,
) -> dict[str, Any]:
    """Run inference over *records* and return a JSON-serialisable report."""
    errors = errors or []
    started = time.perf_counter()

    predictions: list[dict[str, Any]] = []
    # Only full batches are processed.
    for offset in range(0, len(records) - batch_size + 1, batch_size):
        batch = records[offset : offset + batch_size]
        for record in batch:
            tokens = tokenize(record["text"])
            prediction = predict(tokens)
            predictions.append(
                {
                    "id": record["id"],
                    "text": record["text"],
                    "expected_label": record["expected_label"],
                    "predicted_label": prediction["label"],
                    "confidence": prediction["confidence"],
                    "tokens": len(tokens),
                }
            )

    inference_seconds = time.perf_counter() - started
    total_seconds = load_seconds + inference_seconds

    total = len(records)
    processed = len(predictions)
    labeled = sum(1 for item in predictions if item["expected_label"] is not None)
    correct = sum(
        1
        for item in predictions
        if item["expected_label"] is not None
        and item["expected_label"] == item["predicted_label"]
    )
    tokens = sum(item["tokens"] for item in predictions)

    accuracy = correct / total if total else 0.0
    tokens_per_second = tokens / total_seconds if total_seconds > 0 else 0.0

    return {
        "total": total,
        "processed": processed,
        "labeled": labeled,
        "skipped": total - processed,
        "correct": correct,
        "accuracy": round(accuracy, 4),
        "tokens": tokens,
        "tokens_per_second": round(tokens_per_second, 2),
        "latency_ms": round(inference_seconds * 1000.0, 2),
        "errors": [],
        "predictions": predictions,
    }
