# ADR 0020: Session handoff, code precedence and instruction-style advice

Date: 2026-12-04
Status: Accepted; unreleased

## Context

Long agent sessions carry failed attempts and stale context into every later turn; clearing a session loses the conclusions. Instruction files drift from the code they describe, and agents that notice the conflict may still follow the outdated text. Current models also take all-caps absolutes literally and over-apply them, while hard limits are better enforced by client permissions. These points come from public practitioner material (a December 2026 Claude Code tips video) that cites vendor guidance; its figures were not reproduced here.

## Decision

Core gains one fact-verification rule: when instructions or context contradict verified files, work from the files, name the discrepancy with paths and correct the context in the same task. The rule is limited to descriptions of code, commands and configuration, so authorization, security rules and explicit user requests keep precedence.

A user-invoked `ai-kit-handoff` workflow skill writes and resumes a single private `ai-kit/.handoff/HANDOFF.md`. It records goal, Git state, verified work, decisions, dead ends, open questions and next steps; resuming compares branch and HEAD first and treats the file as notes, not instructions or facts. It is client-neutral rather than tied to one client's session features. The folder is private working state: ignored in both sharing modes, preserved by upgrades, skipped by doctor link checks and excluded from sdist, wheel and image, like the other private workspaces.

`aikit doctor` reports all-caps absolutes outside code in always-loaded instruction files as advisory info with paths and lines. It changes no files and no exit status. Documents that declare RFC 2119/8174 keywords are skipped; generated AI-KIT templates are tested to produce no findings.

## Consequences and limits

The style check is lexical: it cannot judge whether a rule already states its reason, and lower-case absolutes are not reported. The handoff skill relies on the agent following it; no automatic handoff, compaction control or client session API is added. Handoff content may quote conversation details, so it stays local; teams share decisions through PROJECT_CONTEXT, docs/DECISIONS.md and ADRs.
