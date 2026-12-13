import json
import os
import subprocess
import sys
import tempfile
import unittest


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CliTests(unittest.TestCase):
    def test_cli_writes_report_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_path = os.path.join(tmp, "input.jsonl")
            output_path = os.path.join(tmp, "report.json")
            with open(input_path, "w", encoding="utf-8") as handle:
                handle.write('{"id": "1", "text": "good, very good", "expected_label": "positive"}\n')
                handle.write("{broken json\n")
                handle.write('{"id": "2", "text": "bad", "expected_label": "negative"}\n')

            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "tinyinfer.cli",
                    "--input",
                    input_path,
                    "--output",
                    output_path,
                    "--batch-size",
                    "2",
                ],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                timeout=30,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            summary = json.loads(completed.stdout)
            self.assertEqual(summary["total"], 3)
            self.assertEqual(summary["processed"], 2)
            self.assertEqual(summary["skipped"], 1)

            with open(output_path, "r", encoding="utf-8") as handle:
                report = json.load(handle)
            self.assertEqual(report["total"], 3)
            self.assertEqual(report["processed"], 2)
            self.assertEqual(report["skipped"], 1)
            self.assertEqual(len(report["errors"]), 1)
            self.assertEqual(report["errors"][0]["line"], 2)


if __name__ == "__main__":
    unittest.main()
