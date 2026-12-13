#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cp -R "$ROOT/repo" "$TMP/repo"
cd "$TMP/repo"

if git apply --check "$ROOT/solution.patch" 2>/dev/null; then
  git apply "$ROOT/solution.patch"
elif command -v patch >/dev/null 2>&1; then
  patch -p1 < "$ROOT/solution.patch"
else
  echo "Need git or patch to apply solution.patch" >&2
  exit 1
fi

echo "=== visible tests ==="
"$PYTHON" -m unittest discover -s tests -v

cp -R "$ROOT/grader/hidden_tests" "$TMP/repo/hidden_tests"
echo "=== hidden tests ==="
"$PYTHON" -m unittest discover -s hidden_tests -v

echo "=== grader ==="
"$PYTHON" "$ROOT/grader/grader.py" \
  --submission "$TMP/repo" \
  --hidden-tests "$ROOT/grader/hidden_tests" \
  --output "$TMP/result.json"
