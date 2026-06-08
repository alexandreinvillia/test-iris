---
description: "Use when editing Iris agent or skill customizations in .github/agents or .github/skills. Preserve discovery text, frontmatter validity, and the shared Iris QA workflow."
applyTo: ".github/agents/**/*.md,.github/skills/**/SKILL.md"
---

# Iris Customization Rules

- Keep `description` fields explicit about when the customization should be used and include likely trigger phrases.
- Do not duplicate large workflow tables across multiple files when the custom agent already owns that guidance.
- Keep skill output sections stable unless the task explicitly changes the contract.
- Preserve the Iris execution order: config first, framework detection only when needed, then planning, generation, or coverage analysis.
- Prefer concise, task-oriented wording over generic QA guidance.
- **Skill Folder Naming Pattern**: All skill folders must follow the `iris-{descriptor}` naming convention (e.g., `iris-load-config`, `iris-test-plan`, `iris-test-generation`). This ensures consistency and clarity across the Iris customization suite.


## Consistency Checks
- Check that AGENTS.md, .github/agents/iris.agent.md and README.md are updated consistently
- Skills that consume config must follow one contract: use shared Iris config from Step 0, and call `iris-load-config` only as fallback for standalone invocation.