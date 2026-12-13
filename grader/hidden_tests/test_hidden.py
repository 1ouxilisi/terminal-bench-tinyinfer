import json
import os
import subprocess
import sys
import tempfile
import unittest

from tinyinfer.model import predict
from tinyinfer.pipeline import load_records, run
from tinyinfer.tokenizer import tokenize


def _line(**values):
    return json.dumps(values, ensure_ascii=False)


class HiddenTaskTests(unittest.TestCase):
    def _write(self, lines):
        handle = tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", suffix=".jsonl", delete=False
        )
        try:
            for line in lines:
                handle.write(line + "\n")
        finally:
            handle.close()
        self.addCleanup(lambda: os.path.exists(handle.name) and os.unlink(handle.name))
        return handle.name

    def test_empty_input(self):
        report = run([], [], batch_size=4)

        self.assertEqual(report["total"], 0)
        self.assertEqual(report["processed"], 0)
        self.assertEqual(report["labeled"], 0)
        self.assertEqual(report["skipped"], 0)
        self.assertEqual(report["correct"], 0)
        self.assertEqual(report["accuracy"], 0.0)
        self.assertEqual(report["tokens"], 0)
        self.assertEqual(report["tokens_per_second"], 0.0)
        self.assertEqual(report["errors"], [])

    def test_all_malformed_lines(self):
        path = self._write(["{bad", "[]", _line(id="x")])

        records, errors = load_records(path)
        report = run(records, errors, batch_size=4)

        self.assertEqual(len(records), 0)
        self.assertEqual(len(errors), 3)
        self.assertEqual(report["total"], 3)
        self.assertEqual(report["processed"], 0)
        self.assertEqual(report["skipped"], 3)
        self.assertEqual(report["accuracy"], 0.0)

    def test_blank_lines_are_not_errors(self):
        path = self._write(
            [
                "",
                _line(id="1", text="good", expected_label="positive"),
                "",
                _line(id="2", text="bad", expected_label="negative"),
                "",
            ]
        )

        records, errors = load_records(path)

        self.assertEqual(len(records), 2)
        self.assertEqual(errors, [])

    def test_no_labels_means_zero_accuracy(self):
        records = [
            {"id": "1", "text": "alpha", "expected_label": None},
            {"id": "2", "text": "beta", "expected_label": None},
            {"id": "3", "text": "gamma", "expected_label": None},
        ]

        report = run(records, [], batch_size=2)

        self.assertEqual(report["processed"], 3)
        self.assertEqual(report["labeled"], 0)
        self.assertEqual(report["correct"], 0)
        self.assertEqual(report["accuracy"], 0.0)

    def test_batch_size_does_not_change_summary(self):
        texts = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta"]
        records = [
            {
                "id": str(index),
                "text": text,
                "expected_label": predict(tokenize(text))["label"],
            }
            for index, text in enumerate(texts)
        ]

        reports = [run(records, [], batch_size=size) for size in (1, 3, 100)]

        keys = ("total", "processed", "labeled", "skipped", "correct", "accuracy", "tokens")
        for report in reports[1:]:
            for key in keys:
                self.assertEqual(report[key], reports[0][key], key)

        first_predictions = [
            (item["id"], item["predicted_label"], item["tokens"])
            for item in reports[0]["predictions"]
        ]
        for report in reports[1:]:
            self.assertEqual(
                [
                    (item["id"], item["predicted_label"], item["tokens"])
                    for item in report["predictions"]
                ],
                first_predictions,
            )

    def test_unicode_tokenization_and_accuracy_rounding(self):
        self.assertEqual(tokenize("你好，世界"), ["你", "好", "，", "世", "界"])

        texts = ["alpha", "beta", "gamma", "delta"]
        labels = [predict(tokenize(text))["label"] for text in texts]
        records = [
            {"id": str(index), "text": text, "expected_label": labels[index]}
            for index, text in enumerate(texts)
        ]
        records[0]["expected_label"] = (
            "negative" if labels[0] == "positive" else "positive"
        )
        records[1]["expected_label"] = (
            "negative" if labels[1] == "positive" else "positive"
        )
        records[2]["expected_label"] = (
            "negative" if labels[2] == "positive" else "positive"
        )

        report = run(records, [], batch_size=4)

        self.assertEqual(report["correct"], 1)
        self.assertEqual(report["labeled"], 4)
        self.assertEqual(report["accuracy"], 0.25)

    def test_invalid_ids_and_labels_are_skipped(self):
        path = self._write(
            [
                _line(id="", text="good", expected_label="positive"),
                _line(id="2", text="good", expected_label="Positive"),
                _line(id="3", text="good", expected_label="positive"),
            ]
        )

        records, errors = load_records(path)

        self.assertEqual(len(records), 1)
        self.assertEqual(len(errors), 2)
        self.assertEqual([item["line"] for item in errors], [1, 2])

    def test_run_does_not_mutate_input_records(self):
        records = [
            {"id": "1", "text": "alpha", "expected_label": "positive"},
            {"id": "2", "text": "beta", "expected_label": None},
        ]
        snapshot = [dict(item) for item in records]

        run(records, [], batch_size=1)

        self.assertEqual(records, snapshot)

    def test_cli_missing_input_fails(self):
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "tinyinfer.cli",
                "--input",
                os.path.join(tempfile.gettempdir(), "definitely-missing-tinyinfer.jsonl"),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )

        self.assertNotEqual(completed.returncode, 0)


if __name__ == "__main__":
    unittest.main()
