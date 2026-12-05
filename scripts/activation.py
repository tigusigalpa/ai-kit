"""Check whether AI clients load the installed AI-KIT instructions, using the `ai-kit status` canary.

Without --run this only reads files: it reports whether each selected client's entry files carry the
canary and how to ask the client. With --run it starts the client's documented headless command in the
project, which uses the client's account and sends the loaded instructions to its model provider.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adapters
import install


PROMPT = "ai-kit status"
REPLY = "AI-KIT active 8d0b44"
CANARY_LINE = f"If the whole message is `{PROMPT}`, reply only `{REPLY}`."
IMPORT = re.compile(r"(?m)^\s*@AGENTS\.md\s*$")


def client_files(name: str, registry: dict) -> list[str]:
    """Files that a client reads at startup: those a live check saw it load, else its registry entries."""
    evidence = registry["activation_evidence"].get(name)
    if evidence:
        return list(evidence["loads"])
    files = sorted(entry for entry, owner in registry["entries"].items() if owner == name)
    files += sorted(destination for _source, destination in registry["optional"].get(name, []))
    return files or ["AGENTS.md"]


def canary_state(target: Path, relative: str) -> str:
    try:
        path = install.safe_path(target, relative)
    except (ValueError, NotADirectoryError):
        return "blocked"
    if not path.is_file():
        return "absent"
    text = path.read_text(encoding="utf-8", errors="replace")
    if REPLY in text:
        return "present"
    if relative != "AGENTS.md" and IMPORT.search(text):
        # Claude imports AGENTS.md, so the shared entry supplies the canary.
        return "imported" if canary_state(target, "AGENTS.md") == "present" else "missing"
    return "missing"


def report(project: Path, clients: list[str] | None = None, *, root: Path = install.ROOT) -> dict:
    registry = install.load_agent_registry(root)
    target = adapters.target_root(project)
    state = adapters.installed_state(target, registry)
    selected = list(state["agents"])
    if clients:
        unknown = sorted(set(clients) - registry["names"])
        if unknown:
            raise ValueError("Unknown client: " + ", ".join(unknown))
        selected = clients
    items = []
    for name in selected:
        files = {relative: canary_state(target, relative) for relative in client_files(name, registry)}
        headless = registry["headless"].get(name)
        executable = shutil.which(headless["command"][0]) if headless else None
        items.append({"client": name, "installed": name in state["agents"], "files": files,
                      "canary": "ready" if files and all(value in {"present", "imported"} for value in files.values())
                      else "missing",
                      "headless": headless, "executable": executable,
                      "live_check": registry["activation_evidence"].get(name)})
    return {"project": str(target), "prompt": PROMPT, "reply": REPLY, "clients": items}


def run_client(target: Path, item: dict, *, timeout: float) -> dict:
    headless = item["headless"]
    if headless is None:
        return {"verdict": "manual", "detail": "No documented headless command; ask the client the prompt."}
    if item["executable"] is None:
        return {"verdict": "unavailable", "detail": f"{headless['command'][0]} is not on PATH."}
    command = [item["executable"]] + [PROMPT if part == "{prompt}" else part for part in headless["command"][1:]]
    try:
        completed = subprocess.run(command, cwd=target, stdin=subprocess.DEVNULL, capture_output=True,
                                   text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"verdict": "failed", "detail": f"No reply within {timeout:g} seconds."}
    except OSError as exc:
        return {"verdict": "failed", "detail": f"Could not start the client: {exc}"}
    # Only the reply counts: tool output on stderr may quote the instruction files themselves.
    reply = completed.stdout.strip()
    if REPLY in reply:
        verdict = "confirmed" if headless["tools"] == "disabled" else "confirmed-with-tools"
    elif completed.returncode != 0:
        # A client that exits with an error (expired login, network, quota) never saw the question;
        # its last error line is shown, but stderr never decides a verdict.
        errors = [line.strip() for line in completed.stderr.splitlines() if line.strip()]
        detail = f"The client exited with code {completed.returncode}"
        return {"verdict": "failed", "exit_code": completed.returncode, "reply": reply[-400:],
                "detail": detail + (": " + errors[-1][:300] if errors else ".")}
    else:
        verdict = "not-confirmed"
    return {"verdict": verdict, "exit_code": completed.returncode, "reply": reply[-400:]}


VERDICT_NOTES = {
    "confirmed": "the client loaded the instructions at startup (tools were disabled).",
    "confirmed-with-tools": "the instructions reached the model; tools were available, so it may have read the file.",
    "not-confirmed": "the reply lacks the canary; the client did not load or follow these entry files.",
}


def render(result: dict) -> str:
    lines = [f"Project: {result['project']}", f"Ask each client: {result['prompt']}  (expected reply: {result['reply']})"]
    for item in result["clients"]:
        lines.append("")
        lines.append(f"{item['client']}: canary {item['canary']}" + ("" if item["installed"] else " (client not installed)"))
        for relative, value in item["files"].items():
            lines.append(f"  {relative}: {value}")
        live = item["live_check"]
        if live:
            lines.append(f"  live check: {live['client']} loaded {', '.join(live['loads'])} ({live['date']})")
        headless = item["headless"]
        if headless:
            shown = " ".join(json.dumps(part) if not part or " " in part else part
                             for part in headless["command"]).replace("{prompt}", json.dumps(result["prompt"]))
            lines.append(f"  headless: {shown}  (tools {headless['tools']}; {headless['evidence']}, {headless['date']})")
            if item["executable"] is None:
                lines.append(f"  {headless['command'][0]} is not on PATH")
        else:
            lines.append("  headless: none documented; ask in the client")
        if "run" in item:
            run = item["run"]
            note = VERDICT_NOTES.get(run["verdict"], run.get("detail", ""))
            lines.append(f"  result: {run['verdict']}: {note}")
            if run.get("reply") and run["verdict"] == "not-confirmed":
                lines.append("  reply: " + run["reply"].replace("\n", " ")[:200])
    if not any("run" in item for item in result["clients"]):
        lines.append("")
        lines.append("Nothing was sent to a client. --run starts the headless commands above with your accounts.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aikit activation", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", nargs="?", type=Path, default=Path("."))
    parser.add_argument("--client", action="append", help="Client to check (repeatable); default: installed clients")
    parser.add_argument("--run", action="store_true", help="Run documented headless commands and check the reply")
    parser.add_argument("--timeout", type=float, default=300.0, help="Seconds to wait for each client (default 300)")
    parser.add_argument("--json", action="store_true", help="Print the machine-readable result")
    args = parser.parse_args(argv)
    try:
        result = report(args.project, args.client)
    except (OSError, ValueError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"Activation check refused: {exc}", file=sys.stderr)
        return 2
    status = 0
    if args.run:
        target = Path(result["project"])
        ran = False
        for item in result["clients"]:
            item["run"] = run_client(target, item, timeout=args.timeout)
            if item["run"]["verdict"] in {"confirmed", "confirmed-with-tools", "not-confirmed", "failed"}:
                ran = True
            if item["run"]["verdict"] in {"not-confirmed", "failed"}:
                status = 1
        if not ran:
            status = 2
    elif any(item["canary"] != "ready" for item in result["clients"]):
        status = 1
    print(json.dumps(result, indent=2) if args.json else render(result))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
