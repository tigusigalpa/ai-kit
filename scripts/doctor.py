"""Offline health check for an AI-KIT-installed application project."""
from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_kit
import install
import router

BUDGETS = {"AGENTS.md": 2500, "ai-kit/CORE.md": 3000}
PROVIDER_FRESHNESS_DAYS = 90
# Always-loaded client instruction files; generated AI-KIT copies are checked by the kit itself.
INSTRUCTION_FILES = ("AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md", "KIMI.md",
                     "MANUS.md", "CONVENTIONS.md", ".cursorrules", ".windsurfrules", ".clinerules", ".roorules",
                     ".github/copilot-instructions.md")
INSTRUCTION_DIRECTORIES = (".claude/rules", ".cursor/rules", ".windsurf/rules", ".devin/rules", ".clinerules",
                           ".roo/rules", ".github/instructions")
INSTRUCTION_LIMIT = 256 * 1024
# All-caps absolutes; current models follow them literally and over-apply them.
EMPHATIC = re.compile(r"(?<![\w-])(NEVER|ALWAYS|MUST(?: NOT)?|DO NOT|IMPORTANT|CRITICAL)(?![\w-])")


def examine(target: Path, *, root: Path = install.ROOT) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []
    try:
        target = target.absolute()
        if install.is_link(target):
            raise ValueError("Refusing a linked target root")
        target = target.resolve()
    except ValueError as exc:
        return {"target": str(target), "installed_version": None, "bundle_version": None,
                "errors": [str(exc)], "warnings": warnings, "info": info}
    report = {"target": str(target),
              "installed_version": None,
              "bundle_version": (root / "VERSION").read_text(encoding="utf-8").strip(),
              "errors": errors, "warnings": warnings, "info": info}
    if not target.is_dir():
        errors.append("Target is not a directory")
        return report
    settings = {}
    try:
        settings = install.read_json(install.safe_path(target, "ai-kit/settings.json"), {})
        install.validate_settings(settings)
        report["instruction_settings"] = install.instruction_settings(settings)
        report["model_recommendation_policy"] = install.model_recommendation_policy(settings)
        report["runtime"] = {"model": None, "reasoning_effort": None, "source": None,
                             "status": "unavailable",
                             "note": "The offline CLI has no parent-session platform telemetry. "
                                     "Configuration and recommendations are not execution evidence."}
        if not install.helper_model_overrides_enabled(settings):
            for relative in [".aider.conf.yml", *(
                    ".codex/agents/" + p.name for p in (root / "integrations/codex-agents").glob("*.toml"))]:
                path = install.safe_path(target, relative)
                if path.is_file() and (relative == ".aider.conf.yml" or re.search(
                        r"(?m)^\s*(?:model|model_reasoning_effort)\s*=", path.read_text(encoding="utf-8"))):
                    warnings.append(f"Native model configuration remains in {relative}; review in the host. "
                                    "AI-KIT does not overwrite custom settings or enforce a session lock.")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        errors.append(f"Invalid installation settings: {exc}")
    state_path = target / "ai-kit" / ".install-state.json"
    if not state_path.is_file():
        errors.append("No installer state found; is AI-KIT installed in this project?")
        return report
    try:
        state = install.read_json(state_path, {})
        install.validate_state(state, target)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        errors.append(f"Invalid installer state: {exc}")
        return report
    report["installed_version"] = state.get("accepted_version")
    installed, bundle = report["installed_version"], report["bundle_version"]
    if install.is_downgrade(installed, bundle):
        warnings.append(f"This project has AI-KIT {installed}, newer than this CLI ({bundle}); upgrade the CLI "
                        "(for example `pipx upgrade ai-kit-python`) before installing or fixing, or the installer "
                        "refuses to downgrade.")
    elif install.is_downgrade(bundle, installed):
        info.append(f"AI-KIT {bundle} is available for this project (installed {installed}): preview with "
                    "`aikit install .` from the project, then `aikit install . --apply --check`; saved choices "
                    "are reused and local edits are preserved.")
    elif installed != bundle:
        info.append("Installed baseline differs from this bundle's VERSION.")
    records = state.get("files", {})
    modified, adapted = [], []
    for relative in sorted(records):
        try:
            path = install.safe_path(target, relative)
        except ValueError as exc:
            errors.append(f"Unsafe recorded path {relative}: {exc}")
            continue
        if not path.is_file():
            errors.append("Missing managed file: " + relative)
        elif not install.same_text(path.read_bytes(), records[relative]["installed_hash"]):
            (adapted if records[relative].get("local_adaptation") else modified).append(relative)
    warnings.extend(f"Modified after installation; rerun the installer to review: {r}" for r in modified)
    info.extend(f"Locally adapted (accepted): {r}" for r in adapted)
    for relative, entries in sorted(state.get("managed_json", {}).items()):
        path = target / relative
        if not path.is_file():
            warnings.append(f"Missing settings file with AI-KIT entries: {relative}")
            continue
        try:
            current = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(current, dict):
                raise ValueError("expected a JSON object")
            for key, values in sorted(entries.items()):
                for value in values:
                    if install.merge_managed_json(current, {}, {key: [value]}) != current:
                        warnings.append(f"AI-KIT entry missing from {relative}: {key} {value}")
        except (OSError, ValueError, UnicodeError) as exc:
            warnings.append(f"Cannot read AI-KIT entries in {relative}: {exc}")
    for relative in sorted(install.project_documents(settings)):
        try:
            document = install.safe_path(target, relative)
        except (OSError, ValueError) as exc:
            errors.append(f"Unsafe project document {relative}: {exc}")
            continue
        if not document.is_file():
            warnings.append("Owned project document missing: " + relative)
    for relative, limit in BUDGETS.items():
        path = target / relative
        if path.is_file() and path.stat().st_size > limit:
            warnings.append(f"Always-loaded entry exceeds budget: {relative}")
    candidates_dir = target / "ai-kit" / ".upstream-cache" / "candidates"
    if candidates_dir.is_dir():
        pending = list(candidates_dir.glob("*/*.metadata.json"))
        if pending:
            warnings.append(f"Pending conflict candidates need review: {len(pending)}")
    providers_dir = target / "ai-kit" / "router" / "providers"
    provider_configs = sorted(providers_dir.glob("*.json")) if providers_dir.is_dir() else []
    for provider in provider_configs:
        try:
            config = json.loads(provider.read_text(encoding="utf-8"))
        except ValueError as exc:
            warnings.append(f"Invalid provider configuration {provider.name}: {exc}")
            continue
        user_supplied = config.get("user_supplied_models") is True
        pending = config.get("verification_status") == "pending"
        for role, spec in config.get("roles", {}).items():
            if "effort" in spec and spec["effort"] not in config.get("supported_efforts", {}).get(role, []):
                warnings.append(f"Unsupported configured effort: {provider.name} role {role}")
        verified = config.get("verified_documentation_date")
        try:
            verified_date = date.fromisoformat(verified) if isinstance(verified, str) else None
        except ValueError:
            verified_date = None
        if user_supplied:
            info.append(f"Provider {provider.name} uses project-supplied local models")
        elif pending:
            info.append(f"Provider {provider.name} verification is pending")
        elif verified_date is None:
            warnings.append(f"Provider {provider.name} lacks a valid verified_documentation_date")
        elif (date.today() - verified_date).days > PROVIDER_FRESHNESS_DAYS:
            warnings.append(f"Provider {provider.name} verification is older than "
                            f"{PROVIDER_FRESHNESS_DAYS} days")
    if settings.get("orchestration") is True:
        try:
            import orchestrate
            config = orchestrate.configuration(target)
            info.append("Optional orchestration installed; API execution " + ("enabled" if config["enabled"] else "disabled"))
        except (OSError, ValueError, TypeError, KeyError) as exc:
            errors.append("Invalid orchestration configuration: " + str(exc))
    selection_path = target / "ai-kit" / "router" / "selection.json"
    if selection_path.is_file():
        try:
            router.validate_selection(json.loads(selection_path.read_text(encoding="utf-8")))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            warnings.append(f"Invalid router selection: {exc}")
    resolved_path = target / "ai-kit" / "router" / "resolved.json"
    if resolved_path.is_file():
        try:
            resolved = json.loads(resolved_path.read_text(encoding="utf-8"))
            if type(resolved.get("schema")) is not int or resolved["schema"] != 1:
                raise ValueError("Unsupported resolved schema; expected schema 1")
            if not isinstance(resolved.get("roles"), dict):
                raise ValueError("Resolved roles must be an object")
        except (ValueError, json.JSONDecodeError) as exc:
            warnings.append(f"Invalid generated router config: {exc}")
    project_json_path = target / "ai-kit" / "project.json"
    project_value = None
    if project_json_path.is_file():
        try:
            project_value = json.loads(project_json_path.read_text(encoding="utf-8"))
            if not isinstance(project_value, dict):
                raise ValueError("Project facts must be a JSON object")
            if type(project_value.get("schema")) is not int or project_value["schema"] != 1:
                raise ValueError("Unsupported project schema; expected schema 1")
            modules = project_value.get("modules")
            if not isinstance(modules, list) or any(not isinstance(m, dict) for m in modules):
                raise ValueError("Project modules must be a list of objects")
        except (ValueError, json.JSONDecodeError, UnicodeError) as exc:
            warnings.append(f"Invalid project.json: {exc}")
            # Later comparisons assume the validated shape.
            project_value = None
    context_path = target / "PROJECT_CONTEXT.md"
    if project_value is not None and context_path.is_file():
        try:
            json_paths = project_module_paths(project_value)
            context_paths = context_module_paths(context_path.read_text(encoding="utf-8"))
            if json_paths != context_paths:
                detail = []
                if context_paths - json_paths:
                    detail.append("only in context: " + ", ".join(sorted(context_paths - json_paths)))
                if json_paths - context_paths:
                    detail.append("only in project.json: " + ", ".join(sorted(json_paths - context_paths)))
                warnings.append("project.json and PROJECT_CONTEXT.md module maps differ (" + "; ".join(detail) + ")")
        except (OSError, UnicodeError) as exc:
            warnings.append(f"Cannot compare module maps: {exc}")
    if project_value is not None:
        freshness_warnings(target, project_value, warnings, info)
    warnings.extend(link_warnings(target))
    report["instruction_style"] = instruction_style(target)
    for path, lines in group_lines(report["instruction_style"]).items():
        info.append(f"Emphatic absolutes in {path} (lines {', '.join(map(str, lines[:5]))}"
                    f"{', ...' if len(lines) > 5 else ''}): give each rule its reason or the safe alternative "
                    "(for example 'ask before deleting files'); enforce hard limits with client permissions.")
    return report


def instruction_files(target: Path) -> list[Path]:
    found = [target / name for name in INSTRUCTION_FILES]
    for directory in INSTRUCTION_DIRECTORIES:
        folder = target / directory
        if folder.is_dir() and not install.is_link(folder):
            found.extend(sorted(p for p in folder.iterdir() if p.suffix in {".md", ".mdc", ""}))
    return [p for p in found if p.is_file() and not install.is_link(p)]


def instruction_style(target: Path) -> list[dict]:
    """Advisory: all-caps absolutes outside code in always-loaded instruction files."""
    findings = []
    for path in instruction_files(target):
        try:
            if path.stat().st_size > INSTRUCTION_LIMIT:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if "RFC 2119" in text or "RFC 8174" in text:
            continue  # Deliberate requirement keywords, not emphasis.
        fenced = False
        for number, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith(("```", "~~~")):
                fenced = not fenced
                continue
            if fenced:
                continue
            for word in EMPHATIC.findall(re.sub(r"`[^`]*`", "", line)):
                findings.append({"path": path.relative_to(target).as_posix(), "line": number, "word": word})
    return findings


def group_lines(findings: list[dict]) -> dict[str, list[int]]:
    grouped: dict[str, list[int]] = {}
    for item in findings:
        lines = grouped.setdefault(item["path"], [])
        if item["line"] not in lines:
            lines.append(item["line"])
    return grouped


def project_module_paths(value: dict) -> set[str]:
    """Module paths recorded in ai-kit/project.json."""
    paths = set()
    for module in value.get("modules", []):
        if isinstance(module, dict) and isinstance(module.get("path"), str):
            paths.add(module["path"])
    return paths


def context_module_paths(text: str) -> set[str]:
    """Module paths in the PROJECT_CONTEXT.md module-map table (canonical /-prefixed rows)."""
    paths = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("| /"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and cells[0].startswith("/"):
            paths.add(cells[0])
    return paths


def freshness_warnings(target: Path, project: dict, warnings: list[str], info: list[str]) -> None:
    """Compare recorded module facts and manifest evidence with current filesystem facts."""
    try:
        facts = install.detect_facts(target)
    except (OSError, ValueError) as exc:
        warnings.append(f"Cannot detect current project facts: {exc}")
        return
    detected = {module["path"]: module for module in facts["modules"]}
    recorded = {module["path"]: module for module in project.get("modules", [])
                if isinstance(module.get("path"), str)}
    for path in sorted(set(detected) - set(recorded)):
        warnings.append("Detected module missing from project facts: " + path)
    for path in sorted(set(recorded) - set(detected)):
        if isinstance(recorded[path].get("manifests"), list) and recorded[path]["manifests"]:
            warnings.append("Recorded module no longer has detected manifests: " + path)
    for path in sorted(set(detected) & set(recorded)):
        expected_profiles = recorded[path].get("profiles")
        if isinstance(expected_profiles, list) and sorted(expected_profiles) != detected[path]["profiles"]:
            warnings.append("Detected profiles differ from project facts at " + path)
    evidence = project.get("evidence")
    if evidence is None:
        info.append("No project fact evidence snapshot; run aikit context snapshot TARGET --apply after bootstrap.")
        return
    if not isinstance(evidence, dict) or evidence.get("schema") != 1 or not isinstance(evidence.get("modules"), list):
        warnings.append("Invalid project fact evidence; rerun aikit context snapshot TARGET --apply.")
        return
    try:
        current = install.project_fact_evidence(target, facts)
    except (OSError, ValueError) as exc:
        warnings.append(f"Cannot refresh project fact evidence: {exc}")
        return
    stored = {item.get("path"): item for item in evidence["modules"] if isinstance(item, dict) and
              isinstance(item.get("path"), str) and isinstance(item.get("manifests"), dict)}
    observed = {item["path"]: item for item in current["modules"]}
    for path in sorted(set(stored) | set(observed)):
        if path not in stored:
            warnings.append("New detected manifest evidence at " + path + "; update context after review.")
        elif path not in observed:
            warnings.append("Recorded manifest evidence no longer detected at " + path + "; update context after review.")
        else:
            if stored[path]["manifests"] != observed[path]["manifests"]:
                warnings.append("Manifest evidence changed at " + path + "; review context facts and commands.")
            if stored[path].get("profiles") != observed[path].get("profiles"):
                warnings.append("Detected profiles changed at " + path + "; review context facts.")
            if stored[path].get("commands") != observed[path].get("commands"):
                warnings.append("Detected commands changed at " + path + "; review context facts and commands.")


def link_warnings(target: Path) -> list[str]:
    """Report broken relative links/anchors in the installed project's Markdown."""
    problems = []
    excluded = {".git", ".upstream-cache", "node_modules", "vendor", ".venv", "venv", "env", "__pycache__",
                ".tox", ".nox", "build", "dist", "target", "site-packages", ".mypy_cache", ".pytest_cache"}
    # Private runtime data stays out of reports: its text may quote dialogues or task inputs.
    private = {".metrics", ".memory", ".handoff", ".design", ".orchestration", ".tasks", ".upstream-cache"}
    for directory, dirs, files in os.walk(target, followlinks=False):
        dirs[:] = [d for d in dirs if d not in excluded and not install.is_link(Path(directory) / d)]
        if Path(directory) == target / "ai-kit":
            dirs[:] = [d for d in dirs if d not in private]
        for name in files:
            path = Path(directory) / name
            if path.suffix != ".md":
                continue
            relative = path.relative_to(target).as_posix()
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                problems.append(f"{relative}: not readable as UTF-8; links were not checked")
                continue
            for link in check_kit.links(text):
                if re.match(r"^[a-z][a-z0-9+.-]*:", link, re.I):
                    continue
                filename, _, anchor = unquote(link).partition("#")
                destination = (path.parent / filename).resolve() if filename else path.resolve()
                try:
                    destination.relative_to(target.resolve())
                except ValueError:
                    problems.append(f"{relative}: link escapes project: {link}")
                    continue
                if not destination.exists():
                    problems.append(f"{relative}: missing link: {link}")
                elif anchor and destination.is_file() and destination.suffix == ".md":
                    try:
                        headings = check_kit.headings(destination.read_text(encoding="utf-8"))
                    except (OSError, UnicodeError):
                        continue
                    if anchor not in headings:
                        problems.append(f"{relative}: missing heading: {link}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--root", type=Path, default=install.ROOT,
                        help="Reference distribution used for the bundle version comparison")
    parser.add_argument("--fix", action="store_true",
                        help="Preview the installer repair plan (a full install/upgrade); local edits are preserved")
    parser.add_argument("--apply", action="store_true",
                        help="With --fix, write the previewed repair plan")
    args = parser.parse_args(argv)
    if args.apply and not args.fix:
        parser.error("--apply requires --fix")
    if args.fix:
        try:
            plan = install.build_plan(args.target, root=args.root)
            applied = install.apply_plan(plan) if args.apply else False
            report = examine(args.target, root=args.root)
        except (OSError, ValueError, UnicodeError, json.JSONDecodeError) as exc:
            print(f"Fix refused: {exc}", file=sys.stderr)
            return 1
        print(json.dumps({"fix": {"preview": not args.apply, "writes": sorted(plan["actions"]),
                                  "conflicts": sorted(plan["conflicts"]), "applied": applied,
                                  "warnings": plan["warnings"]},
                          "report": report}, indent=2))
        return 2 if (plan["conflicts"] or report["errors"]) else 0
    try:
        report = examine(args.target, root=args.root)
    except (OSError, UnicodeError) as exc:
        print(f"Examination failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
