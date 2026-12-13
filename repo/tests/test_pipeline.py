import json
import os
import tempfile
import unittest

from tinyinfer.model import predict
from tinyinfer.pipeline import load_records, run
from tinyinfer.tokenizer import tokenize


def _json_line(**values):
    return json.dumps(values, ensure_ascii=False)


class PipelineTests(unittest.TestCase):
    def _write_lines(self, lines):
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

    def test_load_records_skips_malformed_lines(self):
        path = self._write_lines(
            [
                _json_line(id="1", text="good", expected_label="positive"),
                "{not valid json",
                _json_line(id="2", text="bad", expected_label="negative"),
                _json_line(id="3", expected_label="positive"),
                _json_line(id="4", text="ok", expected_label="neutral"),
            ]
        )

        records, errors = load_records(path)

        self.assertEqual(len(records), 2)
        self.assertEqual(len(errors), 3)
        self.assertEqual([item["line"] for item in errors], [2, 4, 5])

    def test_all_batches_are_processed(self):
        records = [
            {"id": str(index), "text": f"item {index}", "expected_label": None}
            for index in range(5)
        ]

        report = run(records, [], batch_size=2)

        self.assertEqual(report["processed"], 5)
        self.assertEqual(report["skipped"], 0)
        self.assertEqual([item["id"] for item in report["predictions"]], ["0", "1", "2", "3", "4"])

    def test_accuracy_uses_labeled_records(self):
        texts = ["good", "bad", "neutral"]
        labels = [predict(tokenize(text))["label"] for text in texts]
        wrong_label = "positive" if labels[1] == "negative" else "negative"
        records = [
            {"id": "1", "text": texts[0], "expected_label": labels[0]},
            {"id": "2", "text": texts[1], "expected_label": wrong_label},
            {"id": "3", "text": texts[2], "expected_label": None},
        ]

        report = run(records, [], batch_size=4)

        self.assertEqual(report["correct"], 1)
        self.assertEqual(report["labeled"], 2)
        self.assertAlmostEqual(report["accuracy"], 0.5)

    def test_tokens_per_second_ignores_load_time(self):
        records = [
            {"id": str(index), "text": "alpha beta gamma", "expected_label": None}
            for index in range(50)
        ]

        fast_load = run(records, [], batch_size=8, load_seconds=0.0)
        slow_load = run(records, [], batch_size=8, load_seconds=10.0)

        self.assertGreater(fast_load["tokens_per_second"], 0)
        self.assertGreater(
            slow_load["tokens_per_second"],
            fast_load["tokens_per_second"] * 0.5,
        )

    def test_clean_input_has_no_skips(self):
        records = [
            {"id": "1", "text": "good", "expected_label": "positive"},
            {"id": "2", "text": "bad", "expected_label": "negative"},
            {"id": "3", "text": "ok", "expected_label": None},
        ]

        report = run(records, [], batch_size=2)

        self.assertEqual(report["total"], 3)
        self.assertEqual(report["processed"], 3)
        self.assertEqual(report["skipped"], 0)
        self.assertEqual(report["errors"], [])


if __name__ == "__main__":
    unittest.main()
