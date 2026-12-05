# AI-KIT

Portable project instructions, verified context and reusable skills for AI coding agents.

AI-KIT installs a shared instruction layer into an application repository. It gives agents a project module map, stack guidance, engineering workflows and explicit authorization rules. The installer previews changes, preserves existing project documents and reports conflicts before applying an upgrade.

The `ai-kit-python` distribution exposes the `aikit` command. Python 3.10 or later is required; the runtime uses only the standard library. Git supports repository evidence and visibility checks. Application toolchains and AI clients are installed separately.

Keep your chosen model and reasoning effort with `--model-switching-enabled false`, and select mandatory task-focused instructions with `--instruction-profile minimal`. The settings are independent; absent keys preserve legacy true/full behavior. Security, architecture and required checks remain active. These controls govern AI-KIT guidance and generated helper configuration; they do not enforce a platform model lock or change the parent chat's settings.

Installer previews and `aikit doctor .` show effective controls. Unknown parent-session model/effort values remain unavailable rather than being inferred from configuration. See the [complete model/instruction guide](https://github.com/tigusigalpa/ai-kit#keep-your-chosen-model-and-select-instruction-depth).

## Preserve selected models selectively

With general recommendations enabled, `--model-switching-exceptions astra fable k3.1` protects selected families and reasoning effort. Exact model names/IDs are supported too. Append a persistent exception with `aikit install . --protect-model "provider/custom-model-v1" --apply --check`; existing entries/settings are preserved and managed helpers omit static model/effort assignments. Replace the example with your actual model ID.

For one routing call without writes, use `aikit route "Investigate the regression" --project . --preserve-model "provider/custom-model-v1"`. `--current-model` is declared intent, not telemetry. Empty defaults retain compatibility; unknown current models suppress advice when exceptions are configured. User/native configuration and loaded sessions remain subject to host limitations and conflict/reload review.

## Check client activation and hand off sessions (v1.10.0, v1.10.1)

Every client entry carries an activation canary: ask your client exactly `ai-kit status`, and it replies `AI-KIT active 8d0b44` when it loaded AI-KIT. `aikit activation .` shows which entries carry the canary without contacting any client; `aikit activation . --run` asks Claude Code (tools disabled), Codex, Gemini CLI or Kimi through their documented headless commands with your own accounts and checks only the reply. Since v1.10.1 a client that exits with an error is reported as `failed` with its error line, and Kimi, which a live check saw loading AGENTS.md, is checked through that file.

The user-invoked `ai-kit-handoff` skill writes a private `ai-kit/.handoff/HANDOFF.md` (goal, Git state, verified work, decisions, dead ends, next steps) and resumes from it in any client. `aikit doctor .` adds advisory notes on all-caps absolutes in always-loaded instruction files, and upgrades treat files that differ only in line endings as unchanged.

## Install the CLI

For an isolated command-line installation with pipx:

```sh
pipx install ai-kit-python
aikit --version
```

Or install into a Python virtual environment:

```sh
python -m venv .venv
# Activate the environment using your operating system's activation command.
python -m pip install ai-kit-python
aikit --help
```

The package name is `ai-kit-python`; the executable is `aikit`. Never run `pip install aikit`: that is not this project's package name. Installing the CLI does not modify an application project until you run the installer with `--apply`.

## Preview, install and initialize

**Defaults you should know:** new projects use English chat and files; saved project languages survive upgrades. Owner Laravel conventions include no database foreign key constraints. Public UUIDs require the independent `--with-uuid` option for any confirmed stack. For Russian replies and standard conventions, add both flags to preview and apply:

```sh
aikit install /path/to/my-app --agent codex --mode private --chat-language Russian --conventions standard
```

Choices are saved in `ai-kit/settings.json` and reused on upgrades. See [defaults and presets](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/INSTALL.md#choose-your-defaults).

Choose an existing application folder, then preview:

```sh
aikit install /path/to/my-app --agent codex --mode private
```

Review the proposed files and any conflicts. Apply the same selection:

```sh
aikit install /path/to/my-app --agent codex --mode private --apply --check
aikit doctor /path/to/my-app
```

On Windows, use a quoted path such as `"C:\Projects\my-app"`. Add `--agent claude` for Claude Code or choose another supported adapter. Private mode keeps new kit configuration local through ignore policies; team mode shares project instructions. Existing tracked files remain tracked until explicitly untracked.

Open the application in your AI client and invoke `$ai-kit-bootstrap` in Codex or `/ai-kit-bootstrap` in Claude Code. Bootstrap verifies installer drafts against the repository and fills project context from evidence. Other clients can use the [bootstrap prompt](https://github.com/tigusigalpa/ai-kit/blob/main/BOOTSTRAP_PROMPT.md).

## Capabilities

- **Project context:** verified facts, module maps, commands, decisions and continuity instructions.
- **Client adapters:** native entry files and configuration for Codex, Claude Code, Cursor, GitHub Copilot, Gemini CLI, Devin (Windsurf), Cline, Roo, Aider, Kimi and Manus. Use `--agent devin` for current rules; `windsurf` preserves the legacy adapter. Documentation for Kimi and Manus is unverified, and activation in actual clients is unverified.
- **Stack guidance:** Go, PHP, Laravel, Filament, Moodle, Python, JavaScript/TypeScript/Node.js, frontend, libraries, Rust, .NET, Java and Terraform/Helm, selected from project evidence. Server package modules do not imply browser UI.
- **Health and review:** `aikit doctor` reports drift and names upgrade commands; an older CLI refuses to downgrade a newer installation without `--allow-downgrade`. `aikit mcp report` lists project MCP servers without printing secret values. `aikit flags` prints the installer option schema.
- **Conservative upgrades:** existing documents, settings and local adaptations are preserved; conflicts remain reviewable.
- **Engineering workflows:** plan, implement, test, review and document, with explicit Git authorization.
- **Routing and measurement:** offline model role/effort recommendations (no savings are claimed), context selection, metrics and benchmark scaffolding. Live execution needs a separately configured worker.
- **Container guidance:** the kit instructs agents to make new Dockerfiles and services Kubernetes-ready, keep images fresh and clean up after every Docker task. The default `maximum` mode removes all eligible disposable resources, including the dedicated builder cache, without a size threshold, and reclaims host RAM/disk; `--docker-cleanup keep-cache` keeps the dedicated project builder cache and reclaims host resources only on request or observed pressure. Persistent data and unrelated workloads remain protected; installation starts no cleanup or compaction process.

## Optional task workflow (v1.7.0)

Enable `--with-task-workflow` in both installation preview and apply. Adapt the created-once `ai-kit/task.example.json` to the project's actual objective, constraints, acceptance criteria and check commands. The module stays off by default and independent of presets.

`aikit task create|revise|status|transition|check|accept` provides explicit states, private preserved history and check receipts bound to task revision/cycle plus Git HEAD/index/current working files. A changed source version invalidates prior results; missing/failed/stale checks block acceptance. A reviewer must supply evidence for every criterion at the exact checked fingerprint.

Mutations and command execution require `--apply`; previews/status are read-only. Checks use current local permissions and toolchains; this is not a process/network sandbox. Ignored dependencies, services, environment and tool versions need separate review. Acceptance records a local assertion, not authenticated identity or permission to publish. Installation launches no agent/check/model, and automatic coordination is separate. [Full task walkthrough](https://github.com/tigusigalpa/ai-kit#optional-task-workflow-requirements-states-and-checks-tied-to-code).

## Optional integrations

Enable these modules explicitly in both preview and apply:

| Option | Included guidance |
| --- | --- |
| `--with-task-workflow` | Local task requirements/states, source-bound checks and explicit criterion acceptance. |
| `--with-uuid` | Optional public UUID guidance across confirmed languages/technologies; no automatic schema changes. |
| `--with-claude-github` | Human GitHub account verification before authorized Claude commits; no login/config changes during installation. Claude baseline entries suppress its added commit-credit trailer and preserve human authorship. |
| `--with-web-design` | References and briefs, visual systems, UI implementation and acceptance, including a Blade route. |
| `--with-context7` | Version-aware documentation lookup; MCP setup is separate. |
| `--with-security-audit` | Pinned Cloudflare security-audit resources with an explicit entry point. |
| `--with-strix` | Pinned Strix workflow skills with an explicit entry point. |

```sh
aikit install /path/to/my-app --agent codex --agent claude --with-web-design --with-context7
```

Installation runs no audit, security scan, external tool setup or model call. These modules are independent of installation presets.

## Shared dialogue context

`aikit memory import`, `merge` and `export` work locally with two conversations. Supported inputs include selected ChatGPT JSON branches, messages JSON and UTF-8 text/Markdown transcripts. The workflow preserves source references, prepares human review and records explicit keyed contradictions.

Reviewed exports provide ChatGPT Markdown and an OpenRouter JSON request fragment. Pending claims block normal exports; explicit draft exports retain unresolved material. Free-form semantic disagreements require human review. The CLI does not connect accounts, synchronize chat histories or send API requests.

```sh
aikit memory --help
aikit context --help
aikit route "review an interface"
```

## Updates and distribution privacy

Update the CLI with `pipx upgrade ai-kit-python`, or `python -m pip install --upgrade ai-kit-python` inside its virtual environment. Preview the installer against an existing project before applying an upgrade. Updating the CLI alone does not rewrite installed application instructions.

The distribution excludes root maintainer AGENTS.md, PROJECT_CONTEXT.md and WIKI.md, plus private dialogue/metrics/cache paths. Application template counterparts remain included. Secrets and raw project conversations belong outside distribution sources; review exported data before sharing.

A separate [Docker image](https://hub.docker.com/r/tigusigalpa/ai-kit) packages the CLI for container use.

Package releases follow GitHub Release, automated checks and owner approval before PyPI upload through Trusted Publishing. Future stable tags must match VERSION; manual runs default to validation. See the [release procedure](https://github.com/tigusigalpa/ai-kit/blob/main/docs/PYPI.md#release-to-pypi-with-owner-approval).

## Documentation and license

- [Repository and README](https://github.com/tigusigalpa/ai-kit)
- [Documentation site with a command configurator](https://tigusigalpa.github.io/ai-kit-docs/)
- [All guides](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/README.md)
- [Installation and upgrades](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/INSTALL.md)
- [Installer flags and options](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/INSTALLER_FLAGS.md)
- [Windows guide](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/WINDOWS.md)
- [Web Design](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/WEB_DESIGN.md)
- [Dialogue context](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/DIALOGUE_MEMORY.md)
- [Issues](https://github.com/tigusigalpa/ai-kit/issues)

AI-KIT's own code and instructions are MIT licensed. Bundled Cloudflare references retain MIT; bundled Strix references retain Apache-2.0. The complete distribution declares `MIT AND Apache-2.0` and includes the corresponding license texts. External runtimes and application dependencies keep their own licenses.

## Optional orchestration (v1.4.4)

Install with `--with-orchestration` to add scoped Codex helpers and disabled-by-default OpenRouter configuration. `aikit orchestrate` previews selected text tasks, executes only on explicit apply, enforces local admission and capped-key preflight, and retains private observed usage/cost, review and billing reconciliation. It never executes model output. Native helper billing is separate; real trials and savings are unverified. See the [complete guide](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/ORCHESTRATION.md).
