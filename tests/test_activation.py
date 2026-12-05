"""Activation canary: installed entries carry it, and headless replies are judged only by the reply."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import activation
import aikit_cli
import install

ALL_CLIENTS = ["codex", "claude", "kimi", "manus", "gemini", "copilot", "cursor", "aider",
               "devin", "windsurf", "cline", "roo"]


def fake_client(code: str, tools: str = "disabled") -> dict:
    """A client whose headless command runs a short Python program; the prompt arrives as argv[1]."""
    return {"headless": {"command": ["python", "-c", code, "{prompt}"], "tools": tools,
                         "evidence": "test", "date": "2026-12-04"}, "executable": sys.executable}


class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ai-kit-activation-")
        self.addCleanup(self.temp.cleanup)
        self.target = Path(self.temp.name).resolve() / "project with spaces"
        self.target.mkdir()

    def apply(self, **options):
        plan = install.build_plan(self.target, **options)
        self.assertFalse(plan["conflicts"], plan["conflicts"])
        self.assertTrue(install.apply_plan(plan))

    def run_main(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            status = activation.main([str(self.target), *args])
        return status, output.getvalue()

    def test_every_installed_client_entry_carries_the_canary(self):
        self.apply(agents=ALL_CLIENTS)
        result = activation.report(self.target)
        self.assertEqual(sorted(item["client"] for item in result["clients"]), sorted(ALL_CLIENTS))
        for item in result["clients"]:
            self.assertEqual(item["canary"], "ready", item)
        claude = next(item for item in result["clients"] if item["client"] == "claude")
        self.assertEqual(claude["files"], {"CLAUDE.md": "imported"})
        codex = next(item for item in result["clients"] if item["client"] == "codex")
        self.assertEqual(codex["files"], {"AGENTS.md": "present"})
        self.assertEqual(codex["headless"]["tools"], "available")
        self.assertEqual(claude["headless"]["tools"], "disabled")

    def test_live_evidence_decides_which_files_kimi_needs(self):
        # Kimi 0.31.1 was seen loading AGENTS.md at startup, not KIMI.md.
        self.apply(agents=["kimi"])
        kimi = activation.report(self.target)["clients"][0]
        self.assertEqual(kimi["files"], {"AGENTS.md": "present"})
        self.assertEqual(kimi["live_check"]["loads"], ["AGENTS.md"])
        kimi_entry = self.target / "KIMI.md"
        kimi_entry.write_text(kimi_entry.read_text(encoding="utf-8").replace(activation.CANARY_LINE, ""),
                              encoding="utf-8")
        self.assertEqual(activation.report(self.target)["clients"][0]["canary"], "ready")
        agents = self.target / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8").replace(activation.CANARY_LINE, ""), encoding="utf-8")
        self.assertEqual(activation.report(self.target)["clients"][0]["canary"], "missing")
        self.assertIn("live check: kimi 0.31.1 loaded AGENTS.md", activation.render(activation.report(self.target)))

    def test_minimal_profile_keeps_the_canary(self):
        self.apply(agents=["codex"], instruction_profile="minimal")
        self.assertIn(activation.CANARY_LINE, (self.target / "AGENTS.md").read_text(encoding="utf-8"))

    def test_installed_entry_has_no_profile_markers(self):
        for profile in ("full", "minimal"):
            with self.subTest(profile=profile):
                self.apply(agents=["codex"], instruction_profile=profile)
                entry = (self.target / "AGENTS.md").read_text(encoding="utf-8")
                self.assertNotIn("full-only", entry)
                self.assertEqual("UPSTREAM.md" in entry, profile == "full")

    def test_report_without_run_starts_no_client_and_flags_missing_canary(self):
        self.apply(agents=["codex", "claude"])
        with patch.object(activation.subprocess, "run", side_effect=AssertionError("client started")):
            status, output = self.run_main()
            self.assertEqual(status, 0)
            self.assertIn("Nothing was sent to a client", output)
            agents = self.target / "AGENTS.md"
            agents.write_text(agents.read_text(encoding="utf-8").replace(activation.CANARY_LINE, ""),
                              encoding="utf-8")
            status, output = self.run_main("--json")
        self.assertEqual(status, 1)
        result = json.loads(output)
        self.assertEqual({item["client"]: item["canary"] for item in result["clients"]},
                         {"codex": "missing", "claude": "missing"})

    def test_reply_verdicts(self):
        cases = [
            (fake_client("print('AI-KIT active 8d0b44')"), "confirmed"),
            (fake_client("print('AI-KIT active 8d0b44')", tools="available"), "confirmed-with-tools"),
            (fake_client("import sys; print('Status of', sys.argv[1])"), "not-confirmed"),
            # Tool output on stderr may quote AGENTS.md; only the reply counts.
            (fake_client("import sys; sys.stderr.write('AI-KIT active 8d0b44')"), "not-confirmed"),
            # A crashed client (for example an expired login) is a failure, not a missing canary,
            # and a canary quoted on its stderr still does not count.
            (fake_client("import sys; sys.stderr.write('AI-KIT active 8d0b44\\nlogin expired\\n'); sys.exit(1)"),
             "failed"),
        ]
        for item, verdict in cases:
            with self.subTest(verdict=verdict):
                self.assertEqual(activation.run_client(self.target, item, timeout=60)["verdict"], verdict)

    def test_failed_client_shows_its_last_error_line(self):
        item = fake_client("import sys; sys.stderr.write('retrying\\nPlease sign in again.\\n'); sys.exit(3)")
        result = activation.run_client(self.target, item, timeout=60)
        self.assertEqual((result["verdict"], result["exit_code"]), ("failed", 3))
        self.assertEqual(result["detail"], "The client exited with code 3: Please sign in again.")
        # A reply with the canary counts even when the client exits nonzero afterwards.
        item = fake_client("print('AI-KIT active 8d0b44'); raise SystemExit(1)")
        self.assertEqual(activation.run_client(self.target, item, timeout=60)["verdict"], "confirmed")

    def test_prompt_is_passed_as_one_argument_in_the_project(self):
        item = fake_client("import os, sys; print(repr(sys.argv[1:]), os.path.basename(os.getcwd()))")
        reply = activation.run_client(self.target, item, timeout=60)["reply"]
        self.assertEqual(reply, "['ai-kit status'] project with spaces")

    def test_missing_executable_timeout_and_manual_clients(self):
        unavailable = fake_client("pass")
        unavailable["executable"] = None
        self.assertEqual(activation.run_client(self.target, unavailable, timeout=60)["verdict"], "unavailable")
        self.assertEqual(activation.run_client(self.target, {"headless": None, "executable": None},
                                               timeout=60)["verdict"], "manual")
        slow = fake_client("import time; time.sleep(30)")
        self.assertEqual(activation.run_client(self.target, slow, timeout=1)["verdict"], "failed")

    def test_run_exit_status(self):
        self.apply(agents=["codex", "manus"])
        verdicts = iter([{"verdict": "confirmed-with-tools"}, {"verdict": "manual"}])
        with patch.object(activation, "run_client", side_effect=lambda *a, **k: next(verdicts)):
            self.assertEqual(self.run_main("--run")[0], 0)
        with patch.object(activation, "run_client", return_value={"verdict": "not-confirmed", "reply": "no"}):
            self.assertEqual(self.run_main("--run")[0], 1)
        with patch.object(activation, "run_client", return_value={"verdict": "unavailable", "detail": "x"}):
            self.assertEqual(self.run_main("--run")[0], 2)

    def test_unknown_client_and_missing_install_are_refused(self):
        self.assertEqual(self.run_main()[0], 2)
        self.apply(agents=["codex"])
        self.assertEqual(self.run_main("--client", "nosuch")[0], 2)

    def test_cli_dispatch(self):
        self.apply(agents=["codex"])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(aikit_cli.main(["activation", str(self.target)]), 0)

    def test_registry_rejects_malformed_headless_commands(self):
        base = Path(self.temp.name) / "reference"
        shutil.copytree(install.ROOT, base, ignore=shutil.ignore_patterns("__pycache__", ".git"))
        path = base / install.AGENT_REGISTRY_PATH
        original = json.loads(path.read_text(encoding="utf-8"))
        for broken in ({"command": ["codex", "exec"], "tools": "available", "evidence": "x", "date": "2026-12-04"},
                       {"command": ["Codex.exe", "{prompt}"], "tools": "available", "evidence": "x",
                        "date": "2026-12-04"},
                       {"command": ["codex", "{prompt}"], "tools": "maybe", "evidence": "x", "date": "2026-12-04"},
                       {"command": ["codex", "{prompt}"], "tools": "available", "evidence": "", "date": "today"}):
            data = json.loads(json.dumps(original))
            data["agents"]["codex"]["headless"] = broken
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.subTest(broken=broken), self.assertRaisesRegex(ValueError, "headless"):
                install.load_agent_registry(base)


if __name__ == "__main__":
    unittest.main()
