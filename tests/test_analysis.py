import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class AnalysisTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "outputs"

    def write_result(self, run, agent, score, mtime):
        report = self.output / run / agent / "os-std" / "overall.json"
        report.parent.mkdir(parents=True)
        report.write_text(
            json.dumps({"custom": {"overall": {"acc": score}}}), encoding="utf-8"
        )
        os.utime(report, (mtime, mtime))

    def analyze(self, *agents):
        config = self.root / "analysis.yaml"
        config.write_text(
            json.dumps(
                {
                    "definition": {
                        "agent": {agent: {} for agent in agents},
                        "task": {"os-std": {}},
                    }
                }
            ),
            encoding="utf-8",
        )
        report = self.root / "report"
        process = subprocess.run(
            [
                sys.executable,
                "-m",
                "src.analysis",
                "--config",
                str(config),
                "--output",
                str(self.output),
                "--save",
                str(report),
            ],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        return json.loads((report / "result.json").read_text(encoding="utf-8"))[
            "summary"
        ]

    def test_builtin_alias_uses_latest_result(self):
        self.write_result("run-a", "gpt-3.5-turbo-0613", 0.25, 1000)
        self.write_result("run-b", "gpt-3.5-turbo-0613", 0.75, 2000)
        self.assertEqual(
            self.analyze("gpt-3.5-turbo-0613"),
            {"gpt-3.5-turbo": {"os-std": 0.75}},
        )

    def test_custom_agent_and_builtin_alias_keep_distinct_scores(self):
        self.write_result("run", "gpt-3.5-turbo-0613", 0.25, 1000)
        self.write_result("run", "gpt-3.5-turbo", 0.5, 2000)
        self.write_result("run", "local-agent", 0.75, 3000)
        self.assertEqual(
            self.analyze("gpt-3.5-turbo-0613", "gpt-3.5-turbo", "local-agent"),
            {
                "gpt-3.5-turbo-0613": {"os-std": 0.25},
                "gpt-3.5-turbo": {"os-std": 0.5},
                "local-agent": {"os-std": 0.75},
            },
        )

    def test_unconfigured_agent_is_ignored(self):
        self.write_result("run", "llama-2-7b", 0.5, 1000)
        self.assertEqual(self.analyze("gpt-3.5-turbo-0613"), {})


if __name__ == "__main__":
    unittest.main()
