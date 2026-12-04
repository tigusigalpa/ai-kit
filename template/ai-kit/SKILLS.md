# Skill registry

Source skills live in .agents/skills; metadata selects relevant work and the body points to one maintained profile.
Read a skill explicitly when needed and automatic selection has not occurred. Stack discovery is evidence-based; wrappers do not prove the stack.
Bootstrap, review, context-sync and handoff workflows run on an explicit request: /ai-kit-bootstrap in Claude Code, $ai-kit-bootstrap or /skills in Codex; clients without skill support can follow the same file.

| Skill | Profile |
| --- | --- |
| [project-continuity](../.agents/skills/project-continuity/SKILL.md) | Context/procedure |
| [ai-kit-bootstrap](../.agents/skills/ai-kit-bootstrap/SKILL.md) | Workflow: first-session bootstrap (user-invoked) |
| [ai-kit-review](../.agents/skills/ai-kit-review/SKILL.md) | Workflow: change review (user-invoked) |
| [ai-kit-sync-context](../.agents/skills/ai-kit-sync-context/SKILL.md) | Workflow: context sync after work (user-invoked) |
| [ai-kit-handoff](../.agents/skills/ai-kit-handoff/SKILL.md) | Workflow: private session handoff and resume across clients (user-invoked) |
| [security-audit](../.agents/skills/security-audit/SKILL.md) | Optional workflow: security review (user-invoked, --with-security-audit) |
| [strix](../.agents/skills/strix/SKILL.md) | Optional workflow: local Strix scans and findings (user-invoked, --with-strix) |
| [context7-docs](../.agents/skills/context7-docs/SKILL.md) | Optional library documentation lookup (--with-context7; normal discovery) |
| [web-design](../.agents/skills/web-design/SKILL.md) | Optional brief/reference-to-interface workflow (--with-web-design) |
| [laravel-blade-ui](../.agents/skills/laravel-blade-ui/SKILL.md) | Optional confirmed Blade implementation (--with-web-design) |
| [ui-review](../.agents/skills/ui-review/SKILL.md) | Optional visual/interaction acceptance (--with-web-design) |
| [design-extract](../.agents/skills/design-extract/SKILL.md) | Optional requested reference analysis (--with-web-design) |
| [php-work](../.agents/skills/php-work/SKILL.md) | PHP |
| [laravel-work](../.agents/skills/laravel-work/SKILL.md) | LARAVEL |
| [filament-work](../.agents/skills/filament-work/SKILL.md) | FILAMENT |
| [go-work](../.agents/skills/go-work/SKILL.md) | GO |
| [python-work](../.agents/skills/python-work/SKILL.md) | PYTHON |
| [moodle-work](../.agents/skills/moodle-work/SKILL.md) | MOODLE |
| [frontend-work](../.agents/skills/frontend-work/SKILL.md) | FRONTEND |
| [javascript-work](../.agents/skills/javascript-work/SKILL.md) | JAVASCRIPT |
| [library-work](../.agents/skills/library-work/SKILL.md) | LIBRARY |
| [rust-work](../.agents/skills/rust-work/SKILL.md) | RUST |
| [dotnet-work](../.agents/skills/dotnet-work/SKILL.md) | DOTNET |
| [java-work](../.agents/skills/java-work/SKILL.md) | JAVA |
| [infra-work](../.agents/skills/infra-work/SKILL.md) | INFRA |

## Lifecycle

Update the manifest and relevant references/scripts together. Verify frontmatter, paths, discovery, and actual behavior for meaningful changes.
Preserve invocation defaults; no global installation is implied. Claude native copies are managed by the installer and must be updated together with source skills.
Record current facts in project context; do not turn every wrapper into another policy/context copy.
