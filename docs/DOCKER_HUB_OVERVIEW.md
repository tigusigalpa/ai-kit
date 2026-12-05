# AI-KIT

**Give your AI coding agents persistent project context, reusable skills and a consistent engineering workflow.**

AI-KIT installs portable project instructions, stack profiles, client configuration and optional skills into your repository. It helps coding agents understand your project, preserve decisions, follow your conventions and verify their work.

The Docker image packages the installer and CLI helpers with Python, Git, templates and integration resources. You can use AI-KIT without installing Python on your host.

**Release image:** `tigusigalpa/ai-kit:1.10.1` (published and verified).

**New in v1.10.1:** `aikit activation` checks the file each client was seen to load in a live check (Kimi loads AGENTS.md) and reports a client that exits with an error as `failed`. [Release and publication status](https://github.com/tigusigalpa/ai-kit/blob/main/docs/V1_10_1.md).

**New in v1.10.0:** an activation canary in every client entry and `aikit activation` to check that a client really loads AI-KIT, the `ai-kit-handoff` session handoff skill, doctor advice on all-caps instruction absolutes, and line-ending-tolerant upgrades. [Release and publication status](https://github.com/tigusigalpa/ai-kit/blob/main/docs/V1_10_0.md).

**Published platform:** `linux/amd64`

**Source:** [github.com/tigusigalpa/ai-kit](https://github.com/tigusigalpa/ai-kit)

**Python package:** [ai-kit-python 1.10.1](https://pypi.org/project/ai-kit-python/1.10.1/) is published after owner approval; public file hashes match the validated hosted build. [Package verification](https://github.com/tigusigalpa/ai-kit/blob/main/docs/V1_10_1.md#pypi-publication-status).

## What AI-KIT provides

| Capability | Description |
| --- | --- |
| **Persistent project context** | Project facts, module maps, commands, decisions and continuity instructions that agents can reuse across chats. |
| **Configuration for 11 AI clients** | Native entry files and configuration for Codex, Claude Code, Cursor, GitHub Copilot, Gemini CLI, Devin (Windsurf), Cline, Roo, Aider, Kimi and Manus. Documentation for Kimi and Manus is unverified; check activation in your clients with the `ai-kit status` canary. |
| **Stack-specific guidance** | Profiles for Go, PHP, Laravel, Filament, Moodle, Python, JavaScript/TypeScript/Node.js, frontend, libraries, Rust, .NET, Java and Terraform/Helm. |
| **Preview-first installation** | Review proposed changes before writing. Existing project documents and local modifications follow preservation and conflict rules; an older CLI refuses to downgrade a newer installation unless explicitly allowed. |
| **Selected model and effort** | `--model-switching-enabled false` disables AI-KIT model/effort recommendations and helper overrides. It does not enforce a platform lock or change the parent chat. |
| **Instruction profiles** | `--instruction-profile minimal` skips unsolicited workflows, roles and economic optimization; required project/security/architecture/quality rules remain. Missing settings retain true/full. |
| **Optional task workflow** | `--with-task-workflow` adds explicit task definitions, durable states, code-bound check receipts and criterion acceptance. Changed source invalidates prior evidence; private history survives upgrades. |
| **Engineering workflows** | Plan, implement, test, review and document, supported by bootstrap, review, context synchronization and session handoff skills. |
| **Activation check** | Every client entry carries a canary: a client asked exactly `ai-kit status` replies `AI-KIT active 8d0b44` when it loaded AI-KIT. `aikit activation` reads files only; `--run` asks Claude Code, Codex, Gemini CLI or Kimi through their headless commands with your accounts. The command needs those clients, so run it from a host installation rather than this image. |
| **Optional Web Design** | Reference analysis, project briefs, visual systems, stack-aware implementation guidance and UI acceptance criteria, including a Laravel Blade route. |
| **Optional security workflows** | Pinned Cloudflare security-audit references and Strix workflow skills, installed explicitly and invoked on request. |
| **Optional Context7 guidance** | Version-aware documentation lookup workflows, with client connection setup handled separately. |
| **MCP server review** | `aikit mcp report` lists MCP servers from seven clients' project files with transport, URL origin, variable names and approval settings. It hides secret values, warns about literal credentials, plain remote HTTP and auto-approval, and starts or contacts no server. |
| **Shared dialogue context** | Local conversation imports, source references, contradiction review and exports for ChatGPT and OpenRouter. |
| **Routing and evaluation helpers** | Model role and reasoning-effort recommendations (no savings are claimed), context selection, local metrics and benchmark scaffolding. |
| **Optional orchestration** | Native Codex helper configurations and an explicitly invoked OpenRouter text executor with bounded requests, private accounting and review. Native client activation and API credentials are configured separately. |
| **Docker and Kubernetes guidance** | Instructions that tell agents to make new Dockerfiles and services Kubernetes-ready (security, lifecycle, image freshness, deployment), plus a Kubernetes installation-preview Job example. Cleanup after Docker tasks is `maximum` by default or `keep-cache` to keep the dedicated builder cache. |

AI-KIT installs instructions and supporting tools. Your coding client performs the development work.

## What changed in v1.10.1

- A live `ai-kit status` check with Kimi 0.31.1 confirmed that it loads AI-KIT at startup from root AGENTS.md, not KIMI.md. The client registry records such checks as `activation_evidence` (client version, date, loaded files, method), and `aikit activation` inspects those files.
- `aikit activation --run` reports a client that exits with an error before replying (for example an expired login) as `failed` with its last error line, instead of `not-confirmed`.
- Running `python aikit_cli.py` from a source checkout uses that checkout's scripts even when another version of the package is installed. The installed `aikit` command and this image are unaffected.

## What changed in v1.10.0

- Activation canary in every client entry (AGENTS.md, GEMINI.md, KIMI.md, MANUS.md and the Cursor, Copilot, Aider, Devin, Windsurf, Cline and Roo rules; CLAUDE.md imports AGENTS.md). Asked exactly `ai-kit status`, a client that loaded AI-KIT replies `AI-KIT active 8d0b44`.
- `aikit activation TARGET` reports which entries carry the canary and each client's documented headless command, without contacting any client. `--run` starts Claude Code (built-in and MCP tools disabled), Codex, Gemini CLI or Kimi in the project with your accounts and judges only the reply.
- `ai-kit-handoff` workflow skill: a private `ai-kit/.handoff/HANDOFF.md` with goal, Git state, verified work, decisions, dead ends and next steps, resumed in any client after a branch/HEAD check. Ignored in both sharing modes and excluded from packages and this image.
- Core: when instructions contradict verified files, agents work from the files, name the discrepancy and correct the context; authorization and security rules keep precedence.
- `aikit doctor` reports all-caps absolutes outside code in always-loaded instruction files as advisory info. Upgrades, doctor and adapter retirement treat files that differ only in line endings as unchanged.

## Image verification

Verified on 2026-12-05: built from the clean v1.10.1 tag export and passed the offline/read-only CLI smoke with a Windows project mount, all modules, the activation canary, preservation/reruns, build-context privacy and SIGTERM with/without init. All 345 packaged files match the tagged LF source. Anonymous registry manifest/configuration and an immutable offline pull passed; earlier tags remain unchanged and no latest tag is assigned. [Release verification](https://github.com/tigusigalpa/ai-kit/blob/main/docs/V1_10_1.md#docker-hub-publication).

Immutable pull:

```sh
docker pull tigusigalpa/ai-kit@sha256:69440d8ae68e0d93e7512ae74b2e6b56565ca9991f8c7520414189ff186d5439
```

Model controls are instruction/configuration controls, not a platform model lock. Live client activation runs, model/scanner execution and performance trials are separate from image checks.

## Quick persistent exception

From an application folder in PowerShell, preview adding a specific model while preserving existing exceptions and clients:

```powershell
docker run --rm --init --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=256m --mount "type=bind,source=$($PWD.Path),target=/workspace" tigusigalpa/ai-kit:1.10.1 install /workspace --protect-model "provider/custom-model-v1"
```

Replace the example with your model name/ID; repeat with `--apply --check` to save and update managed helpers. Reload the client. To enable the three built-in families, use `--model-switching-enabled true --model-switching-exceptions astra fable k3.1`. `--model-switching-exceptions none` clears the list deliberately.

For a read-only one-call advice guard, use `route "Investigate the regression" --project /workspace --preserve-model "provider/custom-model-v1"`. This does not change another chat or rewrite native helper settings. For conditional advice, --current-model declares the selected model separately from a recommendation's --model. [Full guide and limitations](https://github.com/tigusigalpa/ai-kit#conditional-exceptions-and-quick-model-preservation).

## Pull and check the image

Docker must be running with Linux-container support.

```sh
docker pull tigusigalpa/ai-kit:1.10.1
```

Check the CLI version and help:

```sh
docker run --rm --init --network none --read-only tigusigalpa/ai-kit:1.10.1 --version

docker run --rm --init --network none --read-only \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --tmpfs /tmp:rw,nosuid,nodev,size=256m \
  tigusigalpa/ai-kit:1.10.1 --help
```

Arguments after the image name go directly to `aikit`. Running the image without arguments displays CLI help.

The commands below disable runtime networking. Pulling the image still requires registry access.

## Install into a project: Linux or Bash

Choose an existing application directory. Run as an ordinary host user so the forwarded UID/GID is non-root.

```bash
app_path="$(cd /absolute/path/to/my-app && pwd)"
image="tigusigalpa/ai-kit:1.10.1"

runtime=(
  --rm --init
  --network none
  --read-only
  --cap-drop ALL
  --security-opt no-new-privileges
  --tmpfs /tmp:rw,nosuid,nodev,size=256m
  --user "$(id -u):$(id -g)"
)
```

**Defaults:** new projects use English chat and files; saved project languages survive upgrades. Owner Laravel conventions remain the default; UUID guidance now requires `--with-uuid` independently. For Russian replies and standard conventions, add `--chat-language Russian --conventions standard` after `install /workspace`. Docker cleanup defaults to `maximum`; `--docker-cleanup keep-cache` preserves the dedicated builder cache. For example:

```bash
docker run "${runtime[@]}" \
  --mount "type=bind,source=$app_path,target=/workspace,readonly" \
  "$image" install /workspace --agent codex --chat-language English --conventions standard
```

Choices are saved in `ai-kit/settings.json` and reused on upgrades. [Defaults and presets](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/INSTALL.md#choose-your-defaults).

Preview the installation with a read-only project mount:

```bash
docker run "${runtime[@]}" \
  --mount "type=bind,source=$app_path,target=/workspace,readonly" \
  "$image" install /workspace --agent codex
```

After reviewing the preview, apply using a writable project mount:

```bash
docker run "${runtime[@]}" \
  --mount "type=bind,source=$app_path,target=/workspace" \
  "$image" install /workspace --agent codex --apply --check
```

Check the installed project later:

```bash
docker run "${runtime[@]}" \
  --mount "type=bind,source=$app_path,target=/workspace,readonly" \
  "$image" doctor /workspace
```

`doctor /workspace --fix` previews repairs; with a writable mount, `--fix --apply` writes them.

Files written into `/workspace` persist in the mounted host directory after the container exits.

## Install into a project: Windows PowerShell

Use an existing application folder accessible to Docker Desktop.

```powershell
$appPath = (Resolve-Path -LiteralPath 'C:\Projects\my-app').Path
$image = 'tigusigalpa/ai-kit:1.10.1'

$runtime = @(
    '--rm', '--init',
    '--network', 'none',
    '--read-only',
    '--cap-drop', 'ALL',
    '--security-opt', 'no-new-privileges',
    '--tmpfs', '/tmp:rw,nosuid,nodev,size=256m'
)
```

Preview:

```powershell
docker run @runtime `
  --mount "type=bind,source=$appPath,target=/workspace,readonly" `
  $image install /workspace --agent codex
```

Apply after reviewing the preview:

```powershell
docker run @runtime `
  --mount "type=bind,source=$appPath,target=/workspace" `
  $image install /workspace --agent codex --apply --check
```

Check the installed project:

```powershell
docker run @runtime `
  --mount "type=bind,source=$appPath,target=/workspace,readonly" `
  $image doctor /workspace
```

The image uses UID/GID `10001:10001` by default. Docker Desktop file sharing must permit access to the mounted folder. To select Russian replies and standard conventions, add `--chat-language Russian --conventions standard` to both commands; existing projects retain saved choices.

## Enable optional modules

Optional modules are selected explicitly and remain independent of installation presets.

| Installer option | Installs |
| --- | --- |
| `--with-task-workflow` | Local task definitions/states, code-bound checks and explicit criterion acceptance; no automatic agent coordination. |
| `--with-uuid` | Optional public UUID policy for any confirmed stack; no automatic code/schema changes. |
| `--with-claude-github` | Authenticated human GitHub identity guidance for selected Claude, without installation-time login or Git changes. |
| `--with-web-design` | Design skills, conditional guides and project design documents. |
| `--with-context7` | Context7 documentation lookup guidance and skill entry points. |
| `--with-security-audit` | Pinned Cloudflare security-audit resources and an explicit entry point. |
| `--with-strix` | Pinned Strix workflow references and an explicit entry point. |
| `--with-orchestration` | Codex helper configurations, an orchestration guide and preserved configuration for bounded OpenRouter text tasks. |

For example, in the Bash session above, preview a Codex and Claude Code installation with the design, documentation, security and orchestration modules:

```bash
docker run "${runtime[@]}" \
  --mount "type=bind,source=$app_path,target=/workspace,readonly" \
  "$image" install /workspace \
  --agent codex --agent claude \
  --with-web-design \
  --with-context7 \
  --with-security-audit \
  --with-strix \
  --with-orchestration
```

To apply that selection, use a writable project mount and append `--apply --check`, keeping the same agent and module options.

Installing these modules does not start a security scan, connect an MCP server or invoke a model. External tools and client activation are configured separately.

## Local task workflow

Enable `--with-task-workflow` in both installation preview and apply, then adapt `ai-kit/task.example.json` to the project's actual acceptance criteria and check commands. Use the existing project mount/runtime options above, replacing the arguments after the image name with these CLI arguments:

```text
task create /workspace --from-json ai-kit/task.example.json
task create /workspace --from-json ai-kit/task.example.json --apply
task transition /workspace --task-id catalog-filter --to implementing --apply
task check /workspace --task-id catalog-filter --check-id feature-tests
task check /workspace --task-id catalog-filter --check-id feature-tests --apply
task status /workspace --task-id catalog-filter
```

Replace task/check IDs with those in your definition. Mutations require a writable project mount and explicit `--apply`; status is read-only. Source inspection requires the Git working-tree root. Use `task revise` for changed requirements, then fresh checks, explicit review transitions and `task accept` with current fingerprint/criterion evidence. [Complete task walkthrough](https://github.com/tigusigalpa/ai-kit#optional-task-workflow-requirements-states-and-checks-tied-to-code).

The image contains Python and Git, not application frameworks such as PHP/Node.js. Declared checks must exist in the execution environment. Use the host-installed AI-KIT CLI with the project's toolchain for those checks, or a separately prepared reviewed environment; image installation alone does not supply it. Keep raw credentials out of task commands/evidence. Installation never executes checks.

## Optional orchestration

The module adds `aikit orchestrate run`, `status`, `review` and `reconcile`. Its configuration starts disabled; explicitly choose the model, input files and limits before use.

Explore the commands offline using the Bash runtime options above:

```bash
docker run "${runtime[@]}" "$image" orchestrate --help
```

Preview sends no request and writes nothing. An explicitly applied OpenRouter task requires outbound HTTPS, an intentionally supplied `OPENROUTER_API_KEY`, a dedicated capped key and a writable project mount for reservations and outputs. The offline examples in this Overview intentionally retain `--network none`; follow the [orchestration guide](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/ORCHESTRATION.md) when configuring an authorized live run.

There are no automatic inference retries, model fallbacks or executable tool responses. Billing uncertainty or reserve overruns stop further requests until resolved. API costs are recorded separately from native Codex usage; end-to-end savings require real measurements. Installing helper configurations does not launch a Codex client or delegate work automatically.

## Shared context from conversations

AI-KIT can import two local dialogues and prepare a shared reference state.

Supported inputs include:

- ChatGPT-style conversation JSON with explicit conversation or branch selection when needed.
- OpenRouter-style `messages` JSON.
- UTF-8 text or Markdown transcripts from other clients.

The workflow is:

1. Import each conversation into a private workspace.
2. Merge the imports and generate a review worksheet.
3. Review claims and resolve explicit contradictions.
4. Export ChatGPT Markdown and/or an OpenRouter JSON request fragment.

Explore the commands without mounting any project:

```bash
docker run "${runtime[@]}" "$image" memory --help
docker run "${runtime[@]}" "$image" memory import --help
docker run "${runtime[@]}" "$image" memory merge --help
docker run "${runtime[@]}" "$image" memory export --help
```

Imports, merges and exports preview by default; `--apply` writes local artifacts. Use a writable mount for the workspace and readable mounts for source transcripts.

Normal exports require review. Explicit draft exports can retain pending claims and unresolved alternatives. Free-form semantic disagreements require human review.

ChatGPT output is reference Markdown for manual use. OpenRouter output contains a reference message for your own client to include in a request. This workflow does not synchronize accounts, upload conversations or execute API calls.

See the [shared dialogue context guide](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/DIALOGUE_MEMORY.md).

## Other useful commands

Using the Bash runtime options defined above:

```bash
# Show CLI help.
docker run "${runtime[@]}" "$image" --help

# Validate the bundled AI-KIT distribution.
docker run "${runtime[@]}" "$image" check

# Inspect a routing recommendation.
docker run "${runtime[@]}" "$image" route "review an interface"

# Show provider records.
docker run "${runtime[@]}" "$image" providers

# Print every installer option as JSON.
docker run "${runtime[@]}" "$image" flags
```

`check` validates the bundled distribution. `doctor /workspace` examines an installed application project.

For a project with Web Design enabled:

```bash
docker run "${runtime[@]}" \
  --mount "type=bind,source=$app_path,target=/workspace,readonly" \
  "$image" context select /workspace --workflow web-design
```

Context selection reports the relevant files and their scope. It does not send them to a model.

Review the project's MCP servers without starting them:

```bash
docker run "${runtime[@]}" \
  --mount "type=bind,source=$app_path,target=/workspace,readonly" \
  "$image" mcp report /workspace
```

The JSON report hides secret values and lists warnings. User-level client files outside the project are not read.

## Runtime contract

| Setting | Value |
| --- | --- |
| Entrypoint | `aikit` |
| Default command | `--help` |
| Published platform | `linux/amd64` |
| Default user | UID/GID `10001:10001` |
| Working directory | `/workspace` |
| Temporary writable storage | `/tmp`, supplied by the caller |
| Exposed ports | None |
| Shutdown signal | SIGTERM, handled as PID 1 (`--init` optional) |

The image is a CLI workload. Each invocation runs a command and exits.

Python, Git and AI-KIT resources are bundled. Application toolchains, browsers, Node.js, Composer, model runtimes, MCP connections and the Strix executable are separate.

The examples use a read-only container root and explicit project mounts. Preview commands can use read-only mounts; installation and other explicit writes require writable mounts.

## Updates and reproducible references

To update a project, pull the selected image version, preview installation against the same project folder and review any conflicts before applying. `doctor /workspace` names the commands when the image is newer than the installation. An older image refuses to apply over a newer installation unless you pass `--allow-downgrade` deliberately.

Existing project documents, settings, private dialogue memory and local edits retain the normal preservation rules.

Use the verified immutable reference in the Image verification section after publication. Earlier version tags remain intact and this release does not assign `latest`.

## Documentation and license

- [Source repository and README](https://github.com/tigusigalpa/ai-kit)
- [Documentation site with a command configurator](https://tigusigalpa.github.io/ai-kit-docs/)
- [All guides](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/README.md)
- [Docker usage](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/DOCKER.md)
- [Installer flags and options](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/INSTALLER_FLAGS.md)
- [MCP server review](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/INSTALL.md#review-mcp-servers)
- [Web Design](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/WEB_DESIGN.md)
- [Shared dialogue context](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/DIALOGUE_MEMORY.md)
- [OpenRouter guidance](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/OPENROUTER.md)
- [Optional orchestration](https://github.com/tigusigalpa/ai-kit/blob/main/docs/guide/ORCHESTRATION.md)

AI-KIT is licensed under MIT. Bundled Cloudflare references retain MIT licensing; bundled Strix references retain Apache-2.0 licensing.
