"""Session handoff workflow, its private workspace, and the doctor's instruction-style advice."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import doctor
import install

HANDOFF_SKILL = ".agents/skills/ai-kit-handoff/SKILL.md"


class HandoffAndStyleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ai-kit-handoff-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.target = self.base / "project"
        self.target.mkdir()
        self.source = self.base / "reference"
        shutil.copytree(install.ROOT, self.source, ignore=shutil.ignore_patterns("__pycache__", ".git"))

    def apply(self, **options):
        plan = install.build_plan(self.target, root=self.source, **options)
        self.assertTrue(install.apply_plan(plan))
        return plan

    def write(self, relative: str, text: str) -> Path:
        path = self.target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_handoff_skill_installs_for_source_and_claude_and_is_registered(self):
        self.apply(agents=["codex", "claude"])
        source = (self.target / HANDOFF_SKILL).read_bytes()
        self.assertEqual((self.target / ".claude/skills/ai-kit-handoff/SKILL.md").read_bytes(), source)
        self.assertIn(b"Run only when the user explicitly asks", source)
        self.assertIn("ai-kit-handoff/SKILL.md", (self.target / "ai-kit/SKILLS.md").read_text(encoding="utf-8"))

    def test_handoff_file_is_private_and_survives_upgrades(self):
        self.apply(mode="team", agents=["codex"])
        handoff = self.write("ai-kit/.handoff/HANDOFF.md", "# Handoff\n\nSee [notes](missing.md).\n")
        plan = self.apply(mode="team", agents=["codex"])
        self.assertFalse(any(path.startswith("ai-kit/.handoff/") for path in plan["actions"]))
        self.assertTrue(handoff.is_file())
        report = doctor.examine(self.target, root=self.source)
        self.assertFalse(any(".handoff" in warning for warning in report["warnings"]))
        git = shutil.which("git")
        if git is None:
            self.skipTest("Git is unavailable for the ignore check")
        result = subprocess.run([git, "-C", str(self.target), "init", "-q"], capture_output=True)
        if result.returncode:
            self.skipTest("Git cannot initialize the fixture")
        ignored = subprocess.run([git, "-C", str(self.target), "check-ignore", "-q", "--no-index",
                                  "ai-kit/.handoff/HANDOFF.md"], capture_output=True)
        self.assertEqual(ignored.returncode, 0)

    def test_fresh_installation_has_no_emphatic_absolutes(self):
        self.apply(agents=["codex", "claude", "cursor", "gemini", "copilot"])
        self.assertEqual(doctor.examine(self.target, root=self.source)["instruction_style"], [])

    def test_doctor_reports_emphatic_absolutes_outside_code_as_advice(self):
        self.apply(agents=["codex", "claude"])
        self.write("CLAUDE.local.md", "# Local\n\nNEVER delete files.\nnever is fine in lower case.\n"
                                      "Use `MUST` literally.\n```\nALWAYS inside a fence\n```\n"
                                      "IMPORTANT: deploy only from main. DO NOT skip tests.\n")
        self.write(".claude/rules/extra.md", "MUST-HAVE is a compound, not emphasis.\n")
        report = doctor.examine(self.target, root=self.source)
        found = [(item["path"], item["line"], item["word"]) for item in report["instruction_style"]]
        self.assertEqual(found, [("CLAUDE.local.md", 3, "NEVER"), ("CLAUDE.local.md", 9, "IMPORTANT"),
                                 ("CLAUDE.local.md", 9, "DO NOT")])
        advice = [line for line in report["info"] if line.startswith("Emphatic absolutes in CLAUDE.local.md")]
        self.assertEqual(len(advice), 1)
        self.assertIn("lines 3, 9", advice[0])
        self.assertEqual(report["errors"], [])

    def test_requirement_keyword_documents_are_not_flagged(self):
        self.apply(agents=["codex"])
        self.write("CONVENTIONS.md", "Keywords follow RFC 2119.\n\nClients MUST send a version.\n")
        self.assertEqual(doctor.examine(self.target, root=self.source)["instruction_style"], [])


if __name__ == "__main__":
    unittest.main()
