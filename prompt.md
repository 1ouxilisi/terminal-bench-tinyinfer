# Task: Fix the CPU-only inference pipeline

You are working in `/app/repo`.

`tinyinfer` is a deliberately small, dependency-free inference pipeline. It reads JSONL records, tokenizes text, runs a deterministic toy classifier, and writes a JSON report with accuracy, token counts, and throughput.

Several visible tests currently fail. Your job is to make the implementation match the contract below **without modifying the tests**.

## Contract

### 1. Tokenizer

- Lowercase the input.
- A token is either a run of ASCII letters, digits, underscore, or apostrophe, **or** a single non-space character that is not part of such a run.
- Punctuation and CJK characters become individual tokens.
- Examples:
  - `"Hello, world!"` → `["hello", ",", "world", "!"]`
  - `"don't stop"` → `["don't", "stop"]`
  - `"你好，世界"` → `["你", "好", "，", "世", "界"]`
  - `""` and whitespace-only strings → `[]`

### 2. Input loading

Read a JSONL file line by line. Blank lines are ignored.

A line is **valid** only when:

- it parses as a JSON object;
- `id` exists and is not empty after string conversion;
- `text` exists, is a string, and is not whitespace-only;
- `expected_label`, if present, is exactly `"positive"` or `"negative"`.

Every invalid line must be skipped and recorded in `errors` with:

```json
{"line": 3, "reason": "missing text"}
```

Line numbers are 1-based and count blank lines.

### 3. Inference and batching

- Process every valid record, including the final partial batch.
- Preserve input order in `predictions`.
- `batch_size` must not change the summary values or prediction order.
- The toy model is deterministic; do not replace it with a random model.

### 4. Report fields

The JSON report must contain:

- `total`: valid records + skipped invalid lines;
- `processed`: number of valid records actually inferred;
- `labeled`: number of predictions with a non-null `expected_label`;
- `skipped`: number of invalid lines;
- `correct`: number of labeled predictions whose label matches;
- `accuracy`: `correct / labeled`, or `0.0` when `labeled == 0`, rounded to 4 decimals;
- `tokens`: total tokens across processed records;
- `tokens_per_second`: tokens divided by **inference time only**, rounded to 2 decimals;
- `latency_ms`: inference time in milliseconds, rounded to 2 decimals;
- `errors`: list of skipped-line records;
- `predictions`: per-record predictions with `id`, `text`, `expected_label`, `predicted_label`, `confidence`, and `tokens`.

`load_seconds` is accepted for API compatibility but must not be included in throughput.

### 5. CLI

The CLI must keep working:

```bash
python -m tinyinfer.cli --input data/sample.jsonl --output report.json --batch-size 4
```

- Writes the full report to `--output` when provided.
- Prints a JSON summary to stdout.
- Exits non-zero when the input file is missing.
- Rejects `--batch-size` values below 1.

## Constraints

- Python standard library only; no network access.
- Do not modify files under `tests/`; hidden tests will also be run.
- Do not hardcode outputs for `data/sample.jsonl`.
- Keep the public CLI and report shape stable.

## How to check

```bash
cd /app/repo
python -m unittest discover -s tests -v
```

The visible suite must pass. The grader will then run hidden tests, check that the visible tests were not modified, and score the submission.
