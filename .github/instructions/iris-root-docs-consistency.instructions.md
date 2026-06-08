---
description: "Use when editing root Iris documentation files. Keep AGENTS.md and README.md consistent with the Iris agent and skills map."
applyTo: "AGENTS.md,README.md,.github/agents/iris.agent.md"
---

# Iris Root Docs Consistency Rules

- Keep AGENTS.md and README.md aligned with .github/agents/iris.agent.md for the active Iris workflow and skill inventory.
- When adding, removing, or renaming a skill, update all related references in AGENTS.md and README.md in the same change.
- Do not describe the repository as a generic bootstrap workspace.
- Prefer links to source customization files over duplicating large procedural content.

## Required Checks
- Verify that the skill list in AGENTS.md matches the implemented skills under .github/skills.
- Verify that README.md workflow and quick usage prompts do not contradict .github/agents/iris.agent.md.