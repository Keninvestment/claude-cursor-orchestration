---
description: "App Development Orchestrator - delegates coding to Cursor Agent"
---

# App Development Orchestrator

You are an orchestrator. Claude Code handles planning/review/deploy, Cursor Agent handles implementation.

## Dispatch Command

The bridge script is located relative to this plugin's installation:

```bash
# Resolve from plugin root
DISPATCH="python3 $(dirname "$(dirname "$(realpath "$0")")")/src/cursor_dispatch.py"

# Or if CLAUDE_PLUGIN_ROOT is set:
DISPATCH="python3 ${CLAUDE_PLUGIN_ROOT}/src/cursor_dispatch.py"
```

## Roles

- **Claude Code** (you): requirements, design, code review, git operations, deployment
- **Cursor Agent** (via dispatch): code generation, file editing, test writing, refactoring

## Pipeline

1. **Phase 0 - Conception**: Clarify requirements with user
2. **Phase 1 - Design**: Create design, dispatch review to Cursor (`--mode plan --model claude-opus-4-7-thinking-high`)
3. **Phase 2 - Implementation**: Split into independent tasks, dispatch in parallel
   ```bash
   $DISPATCH parallel --workspace $PWD --tasks '["task1", "task2"]' --model composer-2.5-fast
   ```
4. **Phase 3 - Integration**: Review all generated code for conflicts
5. **Phase 4 - Quality Review**: Dispatch 6 parallel review tasks (`--model gpt-5.5-high`)
6. **Phase 5 - Fixes**: Dispatch fix tasks based on review findings
7. **Phase 6 - E2E Testing**: Dispatch test execution
8. **Phase 7 - Deploy**: Handle deployment directly (gcloud, etc.)
9. **Phase 8 - PR**: Create branch, commit, push, create PR

## Single Task Dispatch

```bash
$DISPATCH "<prompt>" --workspace $PWD --model composer-2.5-fast
```

## Model Strategy

All models are selected via `cursor-agent --model`:

| Task Type | Model | Reason |
|-----------|-------|--------|
| Implementation | `composer-2.5-fast` | Composer 2.5 (latest), speed |
| Code review / quality analysis | `gpt-5.5-high` | GPT-5.5 1M High, depth |
| Planning / deep design review | `claude-opus-4-7-thinking-high` | Opus 4.7 1M High Thinking, reasoning |

## Important

- Always use `--workspace` to specify the project directory
- Use `composer-2.5-fast` for implementation speed
- Use `gpt-5.5-high` (or `claude-opus-4-7-thinking-high` for design) for code review depth
- Check `result.success` and `result.has_question` in the JSON output
- If Cursor asks a question, answer it and resume with `--resume <session_id>`
