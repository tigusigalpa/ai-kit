# ADR 0021: Activation canary

Date: 2026-12-04
Status: Accepted; unreleased

## Context

Installation, documentation review and doctor establish that files exist, not that a client loads them. Every client's activation status stayed unverified, and users had no quick way to tell whether a client reads AGENTS.md or its own entry file.

## Decision

Every client entry source (template AGENTS.md, GEMINI.md, KIMI.md, MANUS.md and the optional adapter rules) carries one identical canary line: asked exactly `ai-kit status`, reply only `AI-KIT active 8d0b44`. CLAUDE.md imports AGENTS.md and needs no copy. The token is fixed and random so that a model cannot produce it without the entry; it does not change with releases, so customized entries do not gain upgrade conflicts each version. `check_kit` requires the line in every entry source; the minimal profile keeps it. To keep the installed AGENTS.md within 2500 bytes with every extra, the installer drops the `full-only` marker comments, which only steer rendering.

`aikit activation TARGET` reads files only by default: per selected client it reports whether the startup entries carry the canary and shows the documented headless command. `--run` starts those commands in the project. Commands live in `integrations/agents.json` as validated `headless` entries with the evidence and date they rest on: Claude Code (`-p` with built-in and MCP tools disabled, from its CLI reference), Codex (`exec`, read-only sandbox, from local `--help`), Gemini CLI (`-p`, headless documentation) and Kimi (`-p`, local `--help`). Only standard output counts, because tool output may quote the instruction files. A reply with tools disabled is `confirmed`; with tools available it is `confirmed-with-tools`, since the model could have read the file.

## Consequences and limits

`--run` uses the user's client accounts and sends the loaded instructions to the model provider, so it is explicit and never part of install, doctor or CI. The kit-level `activation` field in the registry stays as is until a maintainer records a live result. Clients without a headless command (Cursor, Copilot, Aider, Devin, Windsurf, Cline, Roo, Manus) are checked by asking in the client. Headless flags change between client versions; the registry records the evidence date.
