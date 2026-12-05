# ADR 0022: Live activation evidence

Date: 2026-12-05
Status: Accepted

## Context

ADR 0021 left the registry `activation` field unverified until a maintainer recorded a live result. The first live `aikit activation --run` (2026-12-05) showed two gaps. Kimi 0.31.1 answered the canary with no tool calls in its `--output-format stream-json` transcript, but only from root AGENTS.md: with the canary only in KIMI.md it did not answer, so a file check of KIMI.md alone could report a ready client that never loads it. Codex 0.164.0 exited with an expired-login error and an empty reply, which the check reported as `not-confirmed`, as if the client had ignored the instructions.

## Decision

An agent may carry `activation_evidence` in `integrations/agents.json`: client version, date, the files the client was seen to load at startup and the method. `documentation.activation` is `verified` exactly when this evidence exists; the loader validates both, and `check_kit` requires every listed file to be one AI-KIT installs. `aikit activation` checks the recorded files for such a client and shows the live check; other clients keep their registry entries. Kimi records AGENTS.md; KIMI.md stays installed as the explicit fallback entry.

A headless client that exits with an error and no canary in its reply is `failed`, with its last standard-error line as detail. Standard error still never decides a verdict, and a reply with the canary stays confirmed whatever the exit code.

Evidence is tied to a client version and date; a newer client can change what it loads. Only a recorded live run changes the registry; documentation reviews do not.

## Consequences

Kimi's documentation stays unverified while its activation is verified. Codex, Claude Code and Gemini CLI remain unverified until their live runs are recorded. The source CLI fix in the same release (a checkout no longer runs an installed package of another version) has no registry effect.
