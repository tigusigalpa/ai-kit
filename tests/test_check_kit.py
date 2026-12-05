"""Catch concrete metadata, link, template, and checkout regressions."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_kit


class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ai-kit-check-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "reference"
        shutil.copytree(check_kit.ROOT, self.root, ignore=shutil.ignore_patterns("__pycache__", ".git"))

    def check(self):
        # Real Git visibility is exercised by the top-level checker/CI invocation.
        with patch.object(check_kit, "visibility", return_value=[]):
            return check_kit.check(self.root, git="not-invoked")[0]

    def test_clean_distribution(self):
        self.assertEqual(self.check(), [])

    def test_distribution_does_not_require_local_maintainer_files(self):
        for name in check_kit.LOCAL_MAINTAINER_FILES:
            (self.root / name).unlink(missing_ok=True)
        self.assertEqual(self.check(), [])

    def test_private_root_files_are_excluded_without_hiding_project_templates(self):
        for name in check_kit.LOCAL_MAINTAINER_FILES:
            (self.root / name).write_bytes(b"\xff\x00LOCAL_MAINTAINER_DATA")
        self.assertEqual(self.check(), [])
        sources = {p.relative_to(self.root).as_posix() for p in check_kit.source_files(self.root)}
        self.assertTrue(check_kit.LOCAL_MAINTAINER_FILES.isdisjoint(sources))
        for name in check_kit.LOCAL_MAINTAINER_FILES:
            self.assertIn("template/" + name, sources)

    def test_public_document_cannot_depend_on_optional_private_file(self):
        with (self.root / "README.md").open("a", encoding="utf-8") as stream:
            stream.write("\n[Private map](WIKI.md)\n")
        self.assertTrue(any("public link depends on local maintainer file" in error for error in self.check()))

    def test_modified_pinned_package_is_reported(self):
        path = self.root / "template/ai-kit/vendor/security-audit/SKILL.md"
        path.write_bytes(path.read_bytes() + b"\nUnexpected edit.\n")
        self.assertTrue(any("integrity mismatch" in error for error in self.check()))

    def test_upstream_fixture_language_exception_does_not_cover_authored_files(self):
        (self.root / "scripts/unreviewed.txt").write_text("\u043f\u0440\u0438\u0432\u0435\u0442\n", encoding="utf-8")
        self.assertTrue(any("Unexpected Cyrillic" in error for error in self.check()))

    def test_missing_pinned_manifest_is_reported(self):
        (self.root / "integrations/security-audit.json").unlink()
        self.assertTrue(any("pinned security-audit package" in error for error in self.check()))

    def test_git_checkout_binary_metadata_is_excluded(self):
        path = self.root / ".git/objects/binary"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"\xff\x00")
        self.assertEqual(self.check(), [])

    def test_missing_heading_is_reported(self):
        with (self.root / "README.md").open("a", encoding="utf-8") as stream:
            stream.write("\n[Broken](template/PROJECT_CONTEXT.md#nonexistent-heading)\n")
        self.assertTrue(any("missing heading" in error for error in self.check()))

    def test_user_documentation_has_no_size_quota_while_conditional_guides_keep_theirs(self):
        documents = [self.root / "README.md", self.root / "docs/DOCKER_HUB_OVERVIEW.md"]
        for document in documents:
            document.write_bytes(document.read_bytes() + b"\n" + b"Reader documentation.\n" * 6000)
        guide = self.root / "template/ai-kit/WEB-DESIGN.md"
        guide.write_bytes(guide.read_bytes() + b"\n" + b"Conditional instructions.\n" * (check_kit.DOC_BUDGET // 20))
        scoped_overview = self.root / "template/ai-kit/DOCKER_HUB_OVERVIEW.md"
        scoped_overview.write_bytes(b"# Scoped instructions\n\n" + b"Conditional instructions.\n" * (check_kit.DOC_BUDGET // 20))
        with patch.object(check_kit, "visibility", return_value=[]):
            errors, warnings = check_kit.check(self.root, git="not-invoked")
        self.assertEqual(errors, [])
        for document in documents:
            self.assertFalse(any(warning.endswith(str(document)) for warning in warnings))
        self.assertTrue(any(warning.endswith(str(guide)) for warning in warnings))
        self.assertTrue(any(warning.endswith(str(scoped_overview)) for warning in warnings))

    def test_client_entries_must_carry_the_activation_canary(self):
        for relative in ("template/AGENTS.md", "template/GEMINI.md", "integrations/ai-kit.mdc"):
            with self.subTest(relative=relative):
                path = self.root / relative
                original = path.read_text(encoding="utf-8")
                path.write_text(original.replace(check_kit.activation.CANARY_LINE, ""), encoding="utf-8")
                try:
                    self.assertIn("Client entry lacks the activation canary: " + relative, self.check())
                finally:
                    path.write_text(original, encoding="utf-8")
        self.assertFalse([error for error in self.check() if "activation canary" in error])

    def test_root_changelog_has_a_larger_budget_than_ordinary_documents(self):
        changelog = self.root / "CHANGELOG.md"
        base = changelog.read_bytes() + b"\n"
        line = b"- Release entry.\n"

        def warned(size: int) -> bool:
            changelog.write_bytes(base + line * max(0, (size - len(base)) // len(line)))
            with patch.object(check_kit, "visibility", return_value=[]):
                errors, warnings = check_kit.check(self.root, git="not-invoked")
            self.assertEqual(errors, [])
            return any(warning.endswith(str(changelog)) for warning in warnings)

        limit = check_kit.DOCUMENT_BUDGETS["CHANGELOG.md"]
        self.assertGreater(limit, check_kit.DOC_BUDGET)
        self.assertFalse(warned(check_kit.DOC_BUDGET + 4000))
        self.assertTrue(warned(limit + 1000))

    def test_link_cannot_escape_reference(self):
        with (self.root / "README.md").open("a", encoding="utf-8") as stream:
            stream.write("\n[Escape](../../outside.md)\n")
        self.assertTrue(any("escapes reference" in error for error in self.check()))

    def test_skill_folder_name_mismatch(self):
        path = self.root / "template/.agents/skills/go-work/SKILL.md"
        path.write_text(path.read_text().replace("name: go-work", "name: wrong-name"), encoding="utf-8")
        self.assertTrue(any("name/folder mismatch" in error for error in self.check()))

    def test_registry_duplicate_is_reported(self):
        path = self.root / "template/ai-kit/SKILLS.md"
        with path.open("a", encoding="utf-8") as stream:
            stream.write("\n[Repeated](../.agents/skills/go-work/SKILL.md)\n")
        self.assertTrue(any("registry differs" in error for error in self.check()))

    def test_corrupted_strix_reference_is_reported(self):
        path = self.root / "template/ai-kit/vendor/strix/penetration-testing-with-strix/SKILL.md"
        path.write_bytes(path.read_bytes() + b"\nChanged reference.\n")
        self.assertTrue(any("Invalid pinned strix package" in error for error in self.check()))

    def test_missing_strix_manifest_is_reported(self):
        (self.root / "integrations/strix.json").unlink()
        self.assertTrue(any("Missing: integrations/strix.json" in error for error in self.check()))

    def test_history_is_not_installable_project_fact(self):
        path = self.root / "template/PROJECT_CONTEXT.md"
        with path.open("a", encoding="utf-8") as stream:
            stream.write("\nKit review date: 2026-10-08.\n")
        self.assertTrue(any("history leaked" in error for error in self.check()))

    def test_invalid_provider_json_is_failure_not_crash(self):
        path = self.root / "template/ai-kit/router/providers/openai.json"
        path.write_text("{", encoding="utf-8")
        self.assertTrue(any("invalid JSON" in error for error in self.check()))

    def test_provider_effort_outside_supported_list_is_reported(self):
        path = self.root / "template/ai-kit/router/providers/openai.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["roles"]["work"]["effort"] = "ultra"
        path.write_text(json.dumps(config), encoding="utf-8")
        self.assertTrue(any("Unsupported configured effort" in error for error in self.check()))

    def test_active_model_id_in_markdown_is_reported(self):
        with (self.root / "template/ai-kit/ENGINEERING.md").open("a", encoding="utf-8") as stream:
            stream.write("\nRoute this step to claude-opus-5-5.\n")
        self.assertTrue(any("duplicated outside provider configuration" in error
                            for error in self.check()))

    def test_provider_without_verified_date_is_reported(self):
        path = self.root / "template/ai-kit/router/providers/anthropic.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        del config["verified_documentation_date"]
        path.write_text(json.dumps(config), encoding="utf-8")
        self.assertTrue(any("verified_documentation_date" in error for error in self.check()))

    def test_source_enumeration_skips_git_but_keeps_hidden_instructions(self):
        measurement = self.root / "ai-kit/.metrics/private-notes.md"
        measurement.parent.mkdir(parents=True)
        measurement.write_bytes(b"Private runtime data\n")
        sources = {p.relative_to(self.root).as_posix() for p in check_kit.source_files(self.root)}
        self.assertIn(".agents/skills/project-continuity/SKILL.md", sources)
        self.assertIn("template/.agents/skills/go-work/SKILL.md", sources)
        self.assertFalse(any(p.startswith(".git/") for p in sources))
        self.assertFalse(any(p.startswith("ai-kit/.metrics/") for p in sources))
        self.assertIn("template/ai-kit/METRICS.md", sources)

    def test_agent_registry_missing_optional_source_is_reported(self):
        path = self.root / "integrations/agents.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["agents"]["aider"]["optional"] = [{"source": "missing.md", "destination": "CONVENTIONS.md"}]
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
        self.assertTrue(any("optional source missing" in error for error in self.check()))

    def test_agent_registry_entry_missing_from_template_is_reported(self):
        path = self.root / "integrations/agents.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["agents"]["gemini"]["entries"] = ["NOPE.md"]
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
        self.assertTrue(any("entry missing from template" in error for error in self.check()))

    def test_agent_registry_invalid_documentation_metadata_is_reported(self):
        path = self.root / "integrations/agents.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["agents"]["cursor"]["documentation"]["sources"] = []
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
        self.assertTrue(any("Invalid agent registry" in error for error in self.check()))

    def test_activation_evidence_must_name_installed_files_and_match_the_status(self):
        path = self.root / "integrations/agents.json"
        original = json.loads(path.read_text(encoding="utf-8"))
        cases = [
            ("names a file AI-KIT does not install", lambda kimi: kimi["activation_evidence"].update(loads=["NOPE.md"])),
            ("Invalid agent registry", lambda kimi: kimi["activation_evidence"].update(loads=["../AGENTS.md"])),
            ("Invalid agent registry", lambda kimi: kimi["activation_evidence"].update(date="today")),
            ("Invalid agent registry", lambda kimi: kimi.pop("activation_evidence")),
            ("Invalid agent registry", lambda kimi: kimi["documentation"].update(activation="unverified")),
        ]
        for expected, change in cases:
            data = json.loads(json.dumps(original))
            change(data["agents"]["kimi"])
            path.write_text(json.dumps(data) + "\n", encoding="utf-8")
            with self.subTest(expected=expected, data=data["agents"]["kimi"]):
                self.assertTrue(any(expected in error for error in self.check()), self.check())

    def test_agent_registry_missing_documentation_metadata_is_reported(self):
        path = self.root / "integrations/agents.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["agents"]["cursor"]["documentation"]
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
        self.assertTrue(any("Invalid agent registry" in error for error in self.check()))

    def test_project_template_requires_an_empty_evidence_snapshot(self):
        path = self.root / "template/ai-kit/project.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["evidence"]["modules"] = [{"path": "/", "manifests": {"go.mod": "hash"}}]
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
        self.assertTrue(any("must start empty" in error for error in self.check()))

    def test_pending_provider_is_warning_not_error(self):
        path = self.root / "template/ai-kit/router/providers/gemini.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config.pop("verified_documentation_date", None)
        config["verification_status"] = "pending"
        path.write_text(json.dumps(config) + "\n", encoding="utf-8")
        with patch.object(check_kit, "visibility", return_value=[]):
            errors, warnings = check_kit.check(self.root, git="not-invoked")
        self.assertEqual(errors, [])
        self.assertTrue(any("pending" in warning for warning in warnings))


if __name__ == "__main__":
    unittest.main()
