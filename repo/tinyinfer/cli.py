"""Command line entry point for tinyinfer."""

import argparse
import json
import sys
import time

from .pipeline import load_records, run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tinyinfer",
        description="Run a tiny CPU-only inference pipeline over JSONL records.",
    )
    parser.add_argument("--input", required=True, help="Path to a JSONL input file.")
    parser.add_argument("--output", help="Optional path to write the JSON report.")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=4,
        help="Number of records per inference batch (default: 4).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.batch_size < 1:
        parser.error("--batch-size must be >= 1")

    load_started = time.perf_counter()
    records, errors = load_records(args.input)
    load_seconds = time.perf_counter() - load_started

    report = run(
        records,
        errors=errors,
        batch_size=args.batch_size,
        load_seconds=load_seconds,
    )

    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
            handle.write("\n")

    summary = {
        "total": report["total"],
        "processed": report["processed"],
        "skipped": report["skipped"],
        "accuracy": report["accuracy"],
        "tokens": report["tokens"],
        "tokens_per_second": report["tokens_per_second"],
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
