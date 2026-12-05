"""Offline validation of reference/template boundaries, metadata, links, and visibility."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import activation
import install

ROOT = Path(__file__).resolve().parents[1]
# User-facing onboarding/publication copy has no size quota; always-loaded instruction budgets stay separate.
DOC_BUDGET = 24000
UNBOUNDED_DOCUMENTS = frozenset(("README.md", "docs/DOCKER_HUB_OVERVIEW.md"))
# Larger budgets for documents that grow by release; older entries can still move to docs/history.
DOCUMENT_BUDGETS = {"CHANGELOG.md": 64000}
LOCAL_MAINTAINER_FILES = frozenset(("AGENTS.md", "PROJECT_CONTEXT.md", "WIKI.md"))
# Local-only root files: the maintainer files (which have template counterparts) plus a personal Claude entry.
LOCAL_ONLY_FILES = LOCAL_MAINTAINER_FILES | {"CLAUDE.local.md"}
FLAG_SCHEMA = "integrations/installer-flags.json"
FLAG_GUIDE = "docs/guide/INSTALLER_FLAGS.md"



def source_files(root: Path):
    # IDE and tool state is local to a checkout, never a kit source.
    excluded = {".git", "__pycache__", ".upstream-cache", ".pytest_cache", ".mypy_cache", ".ruff_cache",
                ".idea", ".vscode", ".fleet", ".zed", ".nova", ".history", ".claude"}
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in excluded]
        if Path(directory) == root / "ai-kit":
            dirs[:] = [d for d in dirs if d not in {".metrics", ".memory", ".handoff", ".orchestration", ".tasks"}]
        for name in files:
            path = Path(directory) / name
            if path.parent == root and name in LOCAL_ONLY_FILES:
                continue
            if path.suffix != ".pyc":
                yield path


def headings(text: str) -> set[str]:
    result, counts = set(), {}
    opening = None
    for line in text.splitlines():
        if opening is None and fence(line):
            opening = fence(line)
            continue
        if opening is not None:
            if closes(line, opening):
                opening = None
            continue
        if not re.match(r"^#{1,6}\s", line):
            continue
        label = re.sub(r"^#{1,6}\s+", "", line).strip().lower()
        label = re.sub(r"<[^>]+>", "", label)
        label = re.sub(r"[^\w -]", "", label).replace(" ", "-")
        count = counts.get(label, 0)
        counts[label] = count + 1
        result.add(label + (f"-{count}" if count else ""))
    return result


def metadata(text: str) -> dict[str, str]:
    match = re.match(r"\A---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    if not match:
        raise ValueError("Missing frontmatter")
    fields = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            raise ValueError("Unsupported frontmatter line")
        key, value = line.split(":", 1)
        if key in fields:
            raise ValueError("Duplicate frontmatter field")
        value = value.strip()
        fields[key] = json.loads(value) if value.startswith('"') else value
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", fields.get("name", "")):
        raise ValueError("Invalid skill name")
    if not isinstance(fields.get("description"), str) or len(fields["description"]) < 20:
        raise ValueError("Missing useful description")
    return fields


def fence(line: str) -> str | None:
    """Return the fence run that opens or closes a code block on this line, if any."""
    match = re.match(r"^\s*([\x60]{3,}|~{3,})", line)
    return match.group(1) if match else None


def closes(line: str, opening: str) -> bool:
    """CommonMark: a block closes only on a same-character fence at least as long as its opening."""
    run = fence(line)
    return bool(run) and run[0] == opening[0] and len(run) >= len(opening) and line.strip() == run


def strip_fences(text: str) -> str:
    kept, opening = [], None
    for line in text.splitlines(keepends=True):
        if opening is None:
            opening = fence(line)
            if opening is None:
                kept.append(line)
        elif closes(line, opening):
            opening = None
    return "".join(kept)


def links(text: str):
    # Fenced examples, including exported dialogues with longer fences, are data, not Markdown links.
    text = strip_fences(text)
    return re.findall(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", text)


def visibility(root: Path, git: str) -> list[str]:
    errors = []
    with tempfile.TemporaryDirectory(prefix="ai-kit-ignore-") as folder:
        scratch = Path(folder)
        subprocess.run([git, "init", "-q", str(scratch)], check=True, capture_output=True)

        def ignored(path: str) -> bool:
            result = subprocess.run([git, "-c", "core.excludesFile=" + os.devnull,
                                     "-C", str(scratch), "check-ignore", "--no-index", "--", path],
                                    capture_output=True)
            if result.returncode not in {0, 1}:
                raise ValueError(result.stderr.decode(errors="replace"))
            return result.returncode == 0

        (scratch / ".gitignore").write_bytes((root / ".gitignore").read_bytes())
        for relative in sorted(LOCAL_ONLY_FILES):
            if not ignored(relative):
                errors.append("Local maintainer file must be ignored: " + relative)
        for p in source_files(root):
            relative = p.relative_to(root).as_posix()
            if ignored(relative):
                errors.append("Reference source ignored: " + relative)
        # Compose the policy with installer-detected module rules, as apply does.
        (scratch / "package.json").write_text("{}\n", encoding="utf-8")
        (scratch / "pyproject.toml").write_text("[project]\nname = \"scratch\"\n", encoding="utf-8")
        for mode in ("private", "team"):
            policy = (root / "templates" / ("gitignore." + mode)).read_text(encoding="utf-8")
            merged, _ = install.merge_ignore("", policy, install.module_ignores(scratch))
            (scratch / ".gitignore").write_bytes(merged.encode("utf-8"))
            for path in ("AGENTS.md", "PROJECT_CONTEXT.md", "ai-kit/CORE.md", "GEMINI.md",
                         ".agents/skills/go-work/SKILL.md", ".claude/skills/go-work/SKILL.md",
                         ".agents/skills/security-audit/SKILL.md",
                         ".agents/skills/security-audit/agents/openai.yaml",
                         ".claude/skills/security-audit/SKILL.md",
                         "ai-kit/vendor/security-audit/LICENSE", "ai-kit/vendor/security-audit/UPSTREAM.json",
                         ".agents/skills/strix/SKILL.md", ".agents/skills/strix/agents/openai.yaml",
                         ".claude/skills/strix/SKILL.md", "ai-kit/vendor/strix/LICENSE",
                         "ai-kit/vendor/strix/UPSTREAM.json",
                         ".agents/skills/context7-docs/SKILL.md", ".claude/skills/context7-docs/SKILL.md",
                         "ai-kit/CONTEXT7.md",
                         "ai-kit/WEB-DESIGN.md", "ai-kit/web-design/LARAVEL.md",
                         ".agents/skills/web-design/SKILL.md", ".claude/skills/web-design/SKILL.md",
                         ".agents/skills/laravel-blade-ui/SKILL.md", ".claude/skills/laravel-blade-ui/SKILL.md",
                         ".agents/skills/ui-review/SKILL.md", ".claude/skills/ui-review/SKILL.md",
                         ".agents/skills/design-extract/SKILL.md", ".claude/skills/design-extract/SKILL.md",
                         ".agents/hooks/session-start.md", ".agents/hooks/session-start.sh",
                         ".agents/skills/ai-kit-bootstrap/SKILL.md", ".claude/rules/ai-kit-web.md",
                         ".cursor/rules/ai-kit-web.mdc", ".github/instructions/ai-kit-web.instructions.md",
                         ".windsurf/rules/ai-kit-web.md", ".clinerules/ai-kit-web.md",
                         ".windsurf/rules/ai-kit.md", ".devin/rules/ai-kit.md", ".devin/rules/ai-kit-web.md",
                         "ai-kit/UUID.md", "ai-kit/CLAUDE-GITHUB.md", "docs/DECISIONS.md",
                         ".codex/config.toml", ".cursor/mcp.json", ".gemini/settings.json", ".clinerules",
                         ".github/prompts/review.prompt.md", ".aider.conf.yml"):
                if ignored(path) != (mode == "private"):
                    errors.append(f"{mode}: wrong shared visibility: {path}")
            for path in (".env", ".claude/settings.local.json", "ai-kit/.upstream-cache/a",
                         "ai-kit/.tasks/example.json", "ai-kit/.tasks/write.lock",
                         "ai-kit/.metrics/tasks.jsonl", "ai-kit/.metrics/write.lock", "ai-kit/.memory/session/imports/chat.json",
                         "ai-kit/.handoff/HANDOFF.md",
                         "ai-kit/.design/screenshots/home.png", "ai-kit/.design/extractions/DESIGN.md",
                         "go-cache/a", "test.out", "__pycache__/a.pyc", ".idea/workspace.xml",
                         ".netrc", ".pypirc", ".aider.chat.history.md", ".aider.tags.cache.v4/a",
                         "AI-KIT-0.6.5/README.md", "web/.next/cache/a", "__debug_bin1234"):
                if not ignored(path):
                    errors.append(f"{mode}: private/generated data visible: {path}")
            for path in ("composer.lock", "go.mod", "go.sum", "uv.lock", ".env.example",
                         "vendor/modules.txt", "src/SKILL.md", "bin/worker.py", ".cursorignore",
                         ".github/workflows/ci.yml", ".aiderignore"):
                if ignored(path):
                    errors.append(f"{mode}: intended project source ignored: {path}")
            for path in install.OPTIONAL_DOCUMENTS["web-design"]:
                if ignored(path):
                    errors.append(f"{mode}: project design document ignored: {path}")
    return errors


def agent_registry_links(root: Path) -> list[str]:
    """Cross-check registry entries and optional sources against the distribution."""
    errors = []
    registry = install.load_agent_registry(root)
    for entry in registry["entries"]:
        if not (root / "template" / entry).is_file():
            errors.append("Agent registry entry missing from template: " + entry)
    destinations: set[str] = set()
    for agent, items in registry["optional"].items():
        for source, destination in items:
            if not (root / "integrations" / source).is_file():
                errors.append("Agent registry optional source missing: " + source)
            if destination in destinations:
                errors.append("Agent registry destination owned by multiple agents: " + destination)
            destinations.add(destination)
    # Every startup entry carries the same activation canary, or imports AGENTS.md, which does.
    sources = ["template/AGENTS.md"] + ["template/" + entry for entry in registry["entries"]]
    sources += ["integrations/" + source for items in registry["optional"].values() for source, _ in items]
    for relative in sources:
        path = root / relative
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            if activation.CANARY_LINE not in text and not (
                    relative != "template/AGENTS.md" and activation.IMPORT.search(text)):
                errors.append("Client entry lacks the activation canary: " + relative)
    # A live check may only name files AI-KIT installs with the canary.
    installed = {"AGENTS.md", *registry["entries"], *destinations}
    for agent, evidence in sorted(registry["activation_evidence"].items()):
        for relative in evidence["loads"]:
            if relative not in installed:
                errors.append(f"Activation evidence for {agent} names a file AI-KIT does not install: {relative}")
    return errors


def installer_flag_errors(root: Path) -> list[str]:
    """Keep the committed flag schema, the flag guide and SKILL.md in step with the installer parser."""
    errors = []
    schema = install.flag_schema(root)
    committed = root / FLAG_SCHEMA
    if committed.is_file() and json.loads(committed.read_text(encoding="utf-8")) != schema:
        errors.append(f"Stale {FLAG_SCHEMA}: regenerate it with `aikit flags --output {FLAG_SCHEMA}`")
    actual = {option["option"] for option in schema["options"]}
    guide_path = root / FLAG_GUIDE
    if guide_path.is_file():
        guide = guide_path.read_text(encoding="utf-8")
        documented = set(re.findall(r"(?m)^\| `(--[a-z0-9-]+|TARGET)`", guide)) - {"--help"}
        errors.extend(f"Installer flag undocumented in {FLAG_GUIDE}: {name}" for name in sorted(actual - documented))
        errors.extend(f"{FLAG_GUIDE} documents a missing installer flag: {name}" for name in sorted(documented - actual))
        errors.extend(f"Installer flag value undocumented in {FLAG_GUIDE}: {option['option']} {value}"
                      for option in schema["options"] for value in option.get("choices", [])
                      if f"`{value}`" not in guide)
    skill_path = root / "SKILL.md"
    if skill_path.is_file():
        skill = skill_path.read_text(encoding="utf-8")
        words = [option["option"] for option in schema["options"] if option["option"] != "TARGET"]
        words += [value for option in schema["options"] for value in option.get("choices", [])]
        errors.extend("Installer flag or value missing from SKILL.md: " + word for word in words
                      if not re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", skill))
    return errors


def check(root: Path, *, git: str | None = None) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    required = ["VERSION", "LICENSE", "CONTRIBUTING.md", "README.md",
                "Dockerfile", ".dockerignore", "docker/check_version.py", "docker/build-requirements.txt",
                "deploy/k8s/install-preview-job.yaml", "tests/docker_smoke.py", "docs/DOCKER.md",
                "template/AGENTS.md", "template/PROJECT_CONTEXT.md", "template/WIKI.md",
                "template/ai-kit/CORE.md", "template/ai-kit/settings.json",
                "template/ai-kit/project.json", "template/ai-kit/MCP.md",
                "scripts/install.py", "scripts/router.py", "scripts/adr.py", "scripts/changelog.py",
                "scripts/metrics.py", "scripts/context.py", "scripts/adapters.py", "scripts/evaluate.py",
                "scripts/memory.py", "scripts/memory_import.py", "scripts/memory_store.py", "docs/DIALOGUE_MEMORY.md",
                "scripts/benchmark.py", "scripts/adaptive.py", "scripts/learning.py",
                "scripts/__init__.py", "template/ai-kit/METRICS.md",
                "template/ai-kit/stacks/FILAMENT.md", "template/.agents/skills/filament-work/SKILL.md",
                "integrations/agents.json", "integrations/claude-settings.git-ask.json",
                "integrations/claude-settings.data-ask.json", "templates/agent-secrets.ignore",
                "SKILL.md", "template/ai-kit/CONTEXT7.md", "template/.agents/skills/context7-docs/SKILL.md",
                "template/.agents/hooks/session-start.md", "template/.agents/hooks/session-start.sh",
                "template/ai-kit/router/selection.json",
                "template/ai-kit/router/routing.json",
                "template/ai-kit/router/providers/local.json",
                "template/ai-kit/router/providers/gemini.json",
                "templates/gitignore.private", "templates/gitignore.team",
                "aikit_cli.py", "__init__.py", "MANIFEST.in", "pyproject.toml", "tests/wheel_smoke.py",
                "scripts/check_distribution.py", "tests/test_distribution.py", "scripts/orchestrate.py",
                "tests/test_orchestration.py", "scripts/task_workflow.py", "scripts/task_snapshot.py",
                "tests/test_task_workflow.py", "docs/TASK_WORKFLOW.md", "docs/ORCHESTRATION.md", "docs/PYPI.md", "docs/PYPI_DESCRIPTION.md",
                "docker/pypi-requirements.txt", ".github/workflows/publish-pypi.yml",
                "tests/build_distribution.py", "tests/test_pypi_events.py",
                ".github/workflows/check-kit.yml", "docs/IMPLEMENTATION.md",
                "scripts/flags.py", FLAG_SCHEMA, FLAG_GUIDE, "scripts/mcp_report.py",
                ]
    for name in install.OPTIONAL_SKILLS:
        required.extend(["integrations/" + name + ".json", "template/.agents/skills/" + name + "/SKILL.md",
                         "template/.agents/skills/" + name + "/agents/openai.yaml"])
    required.extend("template/" + path for paths in install.OPTIONAL_RESOURCES.values() for path in paths)
    required.extend("template/" + path for paths in install.OPTIONAL_DOCUMENTS.values() for path in paths)
    required.extend("template/.agents/skills/" + name + "/SKILL.md"
                    for name in install.OPTIONAL_ENTRY_POINTS["web-design"])
    for relative in required:
        if not (root / relative).is_file():
            errors.append("Missing: " + relative)
    # Tracked root entries must work in a clean clone, where local maintainer files are absent.
    for entry in ("CLAUDE.md", "KIMI.md", "MANUS.md"):
        path = root / entry
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            for name in sorted(LOCAL_MAINTAINER_FILES):
                if re.search(r"(?m)^\s*@" + re.escape(name) + r"\s*$", text):
                    errors.append(f"{entry} imports local-only {name}; import CONTRIBUTING.md instead")
            if "CONTRIBUTING.md" not in text:
                errors.append(f"{entry} must point to CONTRIBUTING.md")
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8")
        if 'aikit = "aikit.aikit_cli:main"' not in text:
            errors.append("pyproject.toml must declare the aikit console script")
        if "version = {file = [\"VERSION\"]}" not in text:
            errors.append("pyproject.toml must derive its version from VERSION")
    elif not (root / "aikit_cli.py").is_file():
        errors.append("Missing unified CLI entry point")
    vendored_files: set[Path] = set()
    for name in install.OPTIONAL_SKILLS:
        try:
            install.upstream_skill_files(name, root)
            # The verified tree includes upstream tests that are pinned but not installed into projects.
            vendored_files.update(path for path in (root / "template/ai-kit/vendor" / name).rglob("*")
                                  if path.is_file())
        except (OSError, ValueError) as exc:
            errors.append(f"Invalid pinned {name} package: " + str(exc))
    for p in source_files(root):
        if p.is_symlink():
            errors.append("Linked source: " + str(p))
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeError:
            errors.append("Not UTF-8 text: " + str(p))
            continue
        # Pinned upstream Unicode fixtures are external data, not authored project language.
        if p not in vendored_files and re.search(r"[\u0400-\u04ff]", text):
            errors.append("Unexpected Cyrillic project content: " + str(p))
        if p.suffix == ".json":
            try:
                json.loads(text)
            except ValueError as exc:
                errors.append(f"{p}: invalid JSON: {exc}")
        if p.name == "SKILL.md":
            try:
                fields = metadata(text)
                # The repository root is itself a skill; its folder name depends on the checkout.
                expected = "ai-kit" if p.parent == root else p.parent.name
                if fields["name"] != expected:
                    errors.append("Skill name/folder mismatch: " + str(p))
            except (ValueError, TypeError) as exc:
                errors.append(f"{p}: {exc}")
        if p.suffix != ".md":
            continue
        if any(line.rstrip() != line for line in text.splitlines()):
            errors.append("Trailing whitespace: " + str(p))
        if not text.endswith("\n"):
            errors.append("Missing final newline: " + str(p))
        # Immutable upstream references are conditional assets; the entry point retains its budget.
        name = p.relative_to(root).as_posix()
        if (name not in UNBOUNDED_DOCUMENTS and p not in vendored_files
                and len(text.encode()) > DOCUMENT_BUDGETS.get(name, DOC_BUDGET)):
            warnings.append("Large conditional document: " + str(p))
        for target in links(text):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            filename, _, anchor = unquote(target).partition("#")
            destination = (p.parent / filename).resolve() if filename else p.resolve()
            try:
                destination.relative_to(root.resolve())
            except ValueError:
                errors.append(f"{p}: link escapes reference: {target}")
                continue
            if destination.parent == root.resolve() and destination.name in LOCAL_ONLY_FILES:
                errors.append(f"{p}: public link depends on local maintainer file: {target}")
                continue
            if not destination.exists():
                errors.append(f"{p}: missing link: {target}")
            elif anchor and destination.is_file() and destination.suffix == ".md":
                if anchor not in headings(destination.read_text(encoding="utf-8")):
                    errors.append(f"{p}: missing heading: {target}")
    budgets = {"template/AGENTS.md": 2500, "template/ai-kit/CORE.md": 3000,
               "BOOTSTRAP_PROMPT.md": 2000}
    for relative, limit in budgets.items():
        if (root / relative).is_file() and (root / relative).stat().st_size > limit:
            errors.append(f"Always-loaded entry exceeds budget: {relative}")
    registry = root / "template/ai-kit/SKILLS.md"
    if registry.exists():
        expected = {p.parent.name for p in (root / "template/.agents/skills").glob("*/SKILL.md")}
        entries = re.findall(r"\.\./\.agents/skills/([^/]+)/SKILL.md", registry.read_text())
        if expected != set(entries) or len(entries) != len(set(entries)):
            errors.append("Skill registry differs from actual source skills")
    for relative in ("template/PROJECT_CONTEXT.md", "template/docs/DECISIONS.md", "template/CHANGELOG.md"):
        if (root / relative).exists() and re.search(r"2026-\d\d-\d\d|5dd530b9|voice conversation",
                                                   (root / relative).read_text()):
            errors.append("Kit-maintenance history leaked into project template: " + relative)
    project_json = root / "template/ai-kit/project.json"
    if project_json.is_file():
        try:
            value = json.loads(project_json.read_text(encoding="utf-8"))
            if type(value.get("schema")) is not int or value["schema"] != 1:
                raise ValueError("schema must be 1")
            evidence = value.get("evidence")
            if (value.get("modules") != [] or not isinstance(value.get("operations"), dict) or
                    not isinstance(evidence, dict) or evidence.get("schema") != 1 or
                    evidence.get("modules") != []):
                errors.append("Project template project.json must start empty of module facts")
        except (ValueError, json.JSONDecodeError) as exc:
            errors.append("Invalid project template project.json: " + str(exc))
    providers_dir = root / "template" / "ai-kit" / "router" / "providers"
    model_ids: list[str] = []
    if providers_dir.is_dir():
        for provider_path in sorted(providers_dir.glob("*.json")):
            try:
                config = json.loads(provider_path.read_text(encoding="utf-8"))
                if not isinstance(config, dict):
                    raise ValueError("provider must be an object")
                tier = config.get("tier", "cloud")
                if tier not in {"cloud", "local", "free"}:
                    errors.append(f"Unknown provider tier: {provider_path.name}")
                user_supplied = config.get("user_supplied_models") is True
                if "user_supplied_models" in config and not isinstance(config["user_supplied_models"], bool):
                    raise ValueError("user_supplied_models must be a boolean")
                status = config.get("verification_status", "verified")
                if status not in {"verified", "pending"}:
                    errors.append(f"Unknown verification_status: {provider_path.name}")
                verified = config.get("verified_documentation_date")
                if isinstance(verified, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", verified):
                    pass
                elif user_supplied:
                    pass
                elif status == "pending":
                    warnings.append(f"Provider {provider_path.name} verification is pending")
                else:
                    errors.append("Provider lacks a verified_documentation_date: " + provider_path.name)
                supported = config.get("supported_efforts", {})
                if not isinstance(supported, dict):
                    raise ValueError("supported_efforts must be an object")
                roles = config.get("roles")
                if not isinstance(roles, dict) or not roles:
                    raise ValueError("roles must be a nonempty object")
                for role, spec in roles.items():
                    if not isinstance(spec, dict):
                        raise ValueError(f"Invalid role spec: {role}")
                    model = spec.get("model")
                    if model is not None and not isinstance(model, str):
                        raise ValueError(f"Invalid model for role {role}")
                    if model is not None:
                        model_ids.append(model)
                    elif not (user_supplied or status == "pending"):
                        errors.append(f"Provider role lacks a model: {provider_path.name} role {role}")
                    if "effort" in spec:
                        if spec["effort"] not in supported.get(role, []):
                            errors.append(f"Unsupported configured effort: {provider_path.name} role {role}")
                    elif role in supported and not user_supplied:
                        errors.append(f"Role declares supported efforts but uses none: "
                                      f"{provider_path.name} role {role}")
            except (ValueError, KeyError, TypeError) as exc:
                errors.append("Invalid provider configuration: " + str(exc))
    try:
        errors.extend(agent_registry_links(root))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        errors.append("Invalid agent registry: " + str(exc))
    try:
        errors.extend(installer_flag_errors(root))
    except (OSError, ValueError, KeyError) as exc:
        errors.append("Installer flag schema check failed: " + str(exc))
    for p in (root / "template").rglob("*.md"):
        if p in vendored_files:
            # Upstream examples are immutable external data, not active routing selections.
            continue
        text = p.read_text()
        if re.search(r"gpt-[0-9]", text) or any(model_id in text for model_id in model_ids):
            errors.append("Active model IDs duplicated outside provider configuration: " + str(p))
    for mode in ("private", "team"):
        p = root / "templates" / ("gitignore." + mode)
        if p.exists() and any(line in {"SKILL.md", "vendor/"} for line in p.read_text().splitlines()):
            errors.append("Overbroad skill/vendor ignore: " + mode)
    git = git or os.environ.get("AI_KIT_GIT") or shutil.which("git")
    if git:
        try:
            errors.extend(visibility(root, git))
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            errors.append("Git visibility verification failed: " + str(exc))
    else:
        warnings.append("Git unavailable: visibility checks were not run")
    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--git")
    args = parser.parse_args(argv)
    errors, warnings = check(args.root, git=args.git)
    print(json.dumps({"errors": errors, "warnings": warnings}, indent=2))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
