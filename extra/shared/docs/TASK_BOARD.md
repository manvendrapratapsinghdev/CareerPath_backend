# Global Task Board — CareerPath Platform

> Authoritative list of all tasks across all projects.
> The Global Orchestrator creates tasks here. Project agents read from here.
> Tasks reference GLOBAL_TASK_IDs from task_registry.json.

---

## Task States

```
BACKLOG → READY → LOCKED → IN_PROGRESS → REVIEW → DONE
                                           ↓
                                        FAILED → RETRY → IN_PROGRESS
                                           ↓
                                        ESCALATED (human intervention)
```

## Task Format

```
TASK-<GLOBAL_ID>
  Title: <short description>
  PRD: PRD-<NNNN>
  Project: backend | app | admin
  Parent: TASK-<ID> (if subtask)
  Depends On: [TASK-<ID>, ...]
  Blocks: [TASK-<ID>, ...]
  Status: backlog | ready | locked | in_progress | review | done | failed | escalated
  Priority: P0 | P1 | P2 | P3
  Assigned: <project_agent>
  Created: <timestamp>
  Updated: <timestamp>
```

---

## Active Tasks

### Backlog
<!-- Tasks not yet ready for work -->

### Ready
<!-- Tasks with all dependencies met, ready to start -->

### Locked
<!-- Tasks waiting on dependency completion -->

### In Progress
<!-- Tasks currently being worked on -->

### Review
<!-- Tasks completed, pending verification -->

### Done
<!-- Completed tasks (move to archive after 1 sprint) -->

### Failed / Escalated
<!-- Tasks requiring attention -->

---

## Summary

| Status | Count |
|--------|-------|
| Backlog | 0 |
| Ready | 0 |
| Locked | 0 |
| In Progress | 0 |
| Review | 0 |
| Done | 0 |
| Failed | 0 |
| Escalated | 0 |
| **Total** | **0** |

---

## Change Log

| Date | Task ID | Change | Author |
|------|---------|--------|--------|
| 2026-03-26 | — | Task board initialized | Orchestrator |
