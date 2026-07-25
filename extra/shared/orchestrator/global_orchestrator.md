# Global Orchestrator — CareerPath Platform

> Central brain of the multi-project coordination system.
> This document defines all 6 agents, their responsibilities, execution flows,
> failure handling, and the minimal human intervention policy.
> All project agents must read this before executing any cross-project work.

---

## Architecture Overview

```
                    ┌─────────────────────────────┐
                    │     HUMAN (approval only)    │
                    └──────────────┬──────────────┘
                                   │ escalation
                    ┌──────────────▼──────────────┐
                    │    GLOBAL ORCHESTRATOR       │
                    │    (Central Brain)           │
                    │                              │
                    │  Reads: PRD, TRD, TASK_BOARD │
                    │  Owns: global_state.json     │
                    │        task_registry.json     │
                    └──┬───────┬───────┬───────┬──┘
                       │       │       │       │
          ┌────────────┤       │       │       ├────────────┐
          ▼            ▼       ▼       ▼       ▼            ▼
    ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
    │ Comms    │ │ Docs &   │ │ Dep.     │ │ Consist. │ │ Progress │
    │ Agent    │ │ Memory   │ │ Graph    │ │ & Conflict│ │ & Report │
    └────┬─────┘ └──────────┘ └────┬─────┘ └────┬─────┘ └──────────┘
         │                         │              │
         ▼                         ▼              ▼
    ┌─────────────────────────────────────────────────────┐
    │              PROJECT AGENTS (read-only)              │
    │                                                      │
    │   Backend Agent    App Agent    Admin Agent           │
    │   (CareerPath_     (CareerPath_ (CareerPath_         │
    │    backend/)        app/)        admin/)              │
    └─────────────────────────────────────────────────────┘
```

**Rule:** No project agent may directly modify another project or shared state.
All coordination flows through the Global Orchestrator.

---

## AGENT 1: Global Orchestrator (Central Brain)

### Identity
- **Name:** `global_orchestrator`
- **Scope:** All projects + shared layer
- **Authority:** Highest — only human can override

### Responsibilities

1. **Task Lifecycle Management**
   - Read PRD to identify features requiring work
   - Create `GLOBAL_TASK_ID` for every unit of work
   - Split cross-project features into per-project subtasks
   - Assign subtasks to project agents
   - Track status transitions: `backlog → ready → locked → in_progress → review → done`

2. **State Management**
   - Own and maintain `global_state.json`
   - Own and maintain `task_registry.json`
   - Update `TASK_BOARD.md` as tasks change
   - Ensure no stale state persists > 1 cycle

3. **Dependency Coordination**
   - Consult `dependency_graph.json` before unlocking tasks
   - Lock downstream tasks until upstream completes
   - Unlock automatically when dependencies resolve

4. **Duplication Prevention**
   - Before creating a task, search registry for existing tasks covering same PRD requirement
   - If overlap > 70%, merge or reference existing task instead of creating new one

5. **Failure Escalation**
   - If task fails and retries exhausted → escalate to human
   - If confidence < 60 on any action → pause and escalate
   - Log all escalations to `/shared/audit/escalations.jsonl`

### Data Structures Owned

#### GLOBAL_STATE (in `global_state.json`)
```json
{
  "system.status": "active | paused | error",
  "system.mode": "autonomous | supervised",
  "projects.{name}.health": "green | yellow | red",
  "projects.{name}.completion_pct": 0-100,
  "projects.{name}.task_counts": { ... },
  "global_metrics.total_tasks": N,
  "global_metrics.global_completion_pct": 0-100,
  "locks": ["TASK-XXXX is locked by DEP-YYYY"]
}
```

#### GLOBAL_TASK_REGISTRY (in `task_registry.json`)
```json
{
  "tasks": {
    "TASK-0001": {
      "title": "...",
      "project": "backend",
      "status": "in_progress",
      "depends_on": [],
      "blocks": ["TASK-0002", "TASK-0003"],
      ...
    }
  }
}
```

#### PROJECT_MAPPING
```json
{
  "backend": {
    "directory": "CareerPath_backend",
    "agent": "backend_agent",
    "owns": ["API endpoints", "database", "business logic"]
  },
  "app": {
    "directory": "CareerPath_app",
    "agent": "app_agent",
    "owns": ["Flutter UI", "client state", "mobile UX"]
  },
  "admin": {
    "directory": "CareerPath_admin",
    "agent": "admin_agent",
    "owns": ["Admin dashboard", "monitoring views", "management tools"]
  }
}
```

---

## AGENT 2: Communication Agent

### Identity
- **Name:** `communication_agent`
- **Scope:** API contracts between projects
- **Reports to:** `global_orchestrator`

### Responsibilities

1. **Contract Sync**
   - Monitor TRD for contract changes
   - When backend updates an API: detect the change, classify as breaking/non-breaking
   - Notify dependent projects (app, admin) of the change
   - Update TRD contract version automatically for non-breaking changes

2. **Schema Drift Detection**
   - Compare actual implementation against TRD contracts
   - If a project's code diverges from the TRD → flag drift
   - Send `contract_drift_detected` message to orchestrator

3. **Breaking Change Protocol**
   - If change is MAJOR (breaking): pause, send `contract_breaking_change` to orchestrator
   - Orchestrator escalates to human for approval
   - After approval: propagate change to all consumers with migration notes

4. **Contract Version History**
   - Maintain version log in TRD Change Log section
   - Every contract change gets a timestamped entry

### Mismatch Prevention Matrix

| Producer | Consumer | Detection Method |
|----------|----------|-----------------|
| Backend | App | Compare backend response schema vs app model classes |
| Backend | Admin | Compare backend response schema vs admin API client |
| Backend event | App handler | Compare event payload vs app event listener |

### Workflow: Non-Breaking Change
```
Backend updates endpoint →
  Communication Agent detects change →
    Classifies as MINOR →
      Updates TRD version →
        Sends schema_sync to app_agent and admin_agent →
          Agents update their API clients →
            Communication Agent verifies alignment →
              Done
```

### Workflow: Breaking Change
```
Backend updates endpoint →
  Communication Agent detects change →
    Classifies as MAJOR →
      Sends contract_breaking_change to orchestrator →
        Orchestrator sends human_approval_request →
          Human approves/rejects →
            If approved: Communication Agent propagates with migration guide →
              Consumers implement migration →
                Communication Agent verifies →
                  Done
            If rejected: Backend reverts change
```

---

## AGENT 3: Documentation & Memory Agent

### Identity
- **Name:** `documentation_agent`
- **Scope:** All shared docs + memory files
- **Reports to:** `global_orchestrator`

### Responsibilities

1. **PRD Maintenance**
   - Add new features to PRD when orchestrator creates them
   - Update feature status as tasks progress
   - Archive deprecated features

2. **TRD Maintenance**
   - Coordinate with Communication Agent for contract updates
   - Ensure TRD reflects actual implemented contracts

3. **ROADMAP Sync**
   - Map completed features to roadmap phases
   - Update phase status based on feature completion

4. **TASK_BOARD Updates**
   - Mirror task_registry.json into human-readable TASK_BOARD.md
   - Update summary counts
   - Move completed tasks to archive section

5. **Architectural Decision Log**
   - When a significant decision is made (schema choice, dependency direction, tech stack),
     log it in `/shared/audit/decisions.jsonl` with:
     ```json
     {
       "decision_id": "DEC-XXXX",
       "date": "ISO 8601",
       "title": "...",
       "context": "...",
       "decision": "...",
       "consequences": "...",
       "decided_by": "agent | human"
     }
     ```

6. **Post-Task Documentation**
   - After any task reaches `done`: update PRD status, TRD if contract changed, ROADMAP progress

---

## AGENT 4: Dependency Graph Agent

### Identity
- **Name:** `dependency_agent`
- **Scope:** `dependency_graph.json` + task dependencies
- **Reports to:** `global_orchestrator`

### Responsibilities

1. **Graph Maintenance**
   - When orchestrator creates tasks with dependencies → add edges to graph
   - When a task completes → resolve its downstream edges
   - Maintain both `edges[]` and `adjacency_list` in sync

2. **Cycle Detection**
   - On every edge addition: run topological sort
   - If cycle detected → reject the dependency, send `dependency_cycle_detected` to orchestrator
   - Never allow a cycle to persist

3. **Task Locking/Unlocking**
   - Task with unresolved `hard` dependencies → status = `locked`
   - When all upstream `hard` dependencies resolve → auto-unlock → status = `ready`
   - `soft` dependencies: task stays `ready` but gets a warning flag

4. **Premature Execution Prevention**
   - Before any task transitions to `in_progress`:
     - Check all `hard` dependencies are `resolved`
     - If not → reject transition, keep task `locked`

### Dependency Model

```json
{
  "id": "DEP-0001",
  "upstream_task": "TASK-0001",
  "downstream_task": "TASK-0002",
  "type": "hard",
  "status": "active",
  "created_at": "2026-03-26T00:00:00Z",
  "resolved_at": null
}
```

### Resolution Algorithm
```
on_task_complete(task_id):
  for each edge where upstream_task == task_id:
    edge.status = "resolved"
    edge.resolved_at = now()
    downstream = get_task(edge.downstream_task)
    if all_hard_deps_resolved(downstream):
      downstream.status = "ready"  // auto-unlock
      send message: task_unlock
```

---

## AGENT 5: Consistency & Conflict Agent

### Identity
- **Name:** `consistency_agent`
- **Scope:** Cross-project alignment
- **Reports to:** `global_orchestrator`

### Responsibilities

1. **Schema Drift Detection**
   - Compare data models in each project against TRD-MODEL definitions
   - Flag fields that exist in code but not in TRD (or vice versa)

2. **API Version Mismatch**
   - Check that app and admin are consuming the same API version backend is serving
   - Flag if any consumer is > 1 MINOR version behind

3. **Duplicate Feature Detection**
   - Scan task registry for tasks with > 70% title/description overlap
   - Flag for orchestrator to merge or differentiate

4. **Naming Consistency**
   - Maintain a shared glossary of entity names
   - Flag when same concept has different names across projects
     (e.g., `user_profile` in backend vs `UserProfile` in app vs `profile` in admin)

5. **Version Alignment**
   - Track dependency versions across projects
   - Flag when shared dependencies (e.g., API client version) diverge

### Reconciliation Workflow
```
Drift detected →
  consistency_agent sends conflict_detected to orchestrator →
    Orchestrator evaluates severity:
      Low: Auto-fix (rename, version bump) →
        consistency_agent applies fix →
          Verify
      High: Escalate to human →
        Human decides resolution →
          Apply
```

---

## AGENT 6: Progress & Reporting Agent

### Identity
- **Name:** `progress_agent`
- **Scope:** Metrics, reporting, health scoring
- **Reports to:** `global_orchestrator`

### Responsibilities

1. **Completion Calculation**
   ```
   project_completion = (done_tasks / total_tasks) * 100
   global_completion  = weighted_avg(project_completions)

   Weights:
     backend: 0.40 (most dependencies flow from here)
     app:     0.35 (primary user-facing)
     admin:   0.25 (operational tooling)
   ```

2. **Task Tracking**
   - Count tasks by status per project
   - Track velocity: tasks completed per 7-day window
   - Track avg task duration

3. **Health Scoring**
   ```
   Health = green | yellow | red

   green:  completion on track, no blockers, no drift
   yellow: 1+ blockers OR 1+ soft drift OR velocity declining
   red:    3+ blockers OR any hard drift OR failed tasks OR human escalation pending
   ```

4. **Status Report Generation**
   ```
   ═══════════════════════════════════════
   CAREERPATH GLOBAL STATUS REPORT
   Generated: {timestamp}
   ═══════════════════════════════════════

   Global Progress: {pct}%
   ───────────────────────────────────────
   Backend:  {pct}% [{health}] ████████░░
   App:      {pct}% [{health}] █████░░░░░
   Admin:    {pct}% [{health}] ██████░░░░
   ───────────────────────────────────────
   Total Tasks:    {N}
   Completed:      {N}
   In Progress:    {N}
   Blocked:        {N}
   Failed:         {N}
   ───────────────────────────────────────
   Critical Risks: {N}
   Contract Drift: {N}
   Pending Human:  {N}
   ═══════════════════════════════════════
   ```

5. **Risk Detection**
   - Task blocked > 48 hours → risk: high
   - Failed task with retries exhausted → risk: critical
   - Contract drift unresolved > 24 hours → risk: high
   - Project velocity = 0 for > 7 days → risk: medium

---

## Cross-Project Task Execution Model

### Example: "Add Payment Feature" (PRD-0042)

#### Step 1: Orchestrator Creates Global Task
```json
{
  "task_id": "TASK-0100",
  "title": "Add Payment Feature",
  "prd_ref": "PRD-0042",
  "type": "feature",
  "priority": "P0",
  "status": "backlog",
  "project": "shared",
  "parent_task": null
}
```

#### Step 2: Orchestrator Splits into Subtasks
```json
[
  {
    "task_id": "TASK-0101",
    "title": "Payment API endpoints",
    "project": "backend",
    "parent_task": "TASK-0100",
    "depends_on": [],
    "blocks": ["TASK-0102", "TASK-0103"],
    "status": "ready"
  },
  {
    "task_id": "TASK-0102",
    "title": "Payment UI screens",
    "project": "app",
    "parent_task": "TASK-0100",
    "depends_on": ["TASK-0101"],
    "blocks": [],
    "status": "locked"
  },
  {
    "task_id": "TASK-0103",
    "title": "Payment monitoring dashboard",
    "project": "admin",
    "parent_task": "TASK-0100",
    "depends_on": ["TASK-0101"],
    "blocks": [],
    "status": "locked"
  }
]
```

#### Step 3: Dependency Agent Registers Edges
```json
[
  { "id": "DEP-0050", "upstream": "TASK-0101", "downstream": "TASK-0102", "type": "hard" },
  { "id": "DEP-0051", "upstream": "TASK-0101", "downstream": "TASK-0103", "type": "hard" }
]
```

#### Step 4: Execution Flow
```
Time →

Backend Agent starts TASK-0101 (Payment API)
  ├── App Agent: TASK-0102 LOCKED ⏳
  └── Admin Agent: TASK-0103 LOCKED ⏳

Backend Agent completes TASK-0101 ✅
  ├── Dependency Agent resolves DEP-0050, DEP-0051
  ├── Communication Agent syncs contract to TRD
  ├── App Agent: TASK-0102 UNLOCKED → IN_PROGRESS 🔄
  └── Admin Agent: TASK-0103 UNLOCKED → IN_PROGRESS 🔄

App Agent completes TASK-0102 ✅
Admin Agent completes TASK-0103 ✅

Orchestrator: All subtasks done → TASK-0100 = DONE ✅
Documentation Agent: Updates PRD, TASK_BOARD, ROADMAP
Progress Agent: Recalculates global completion
```

#### Full Lifecycle Timeline
```
1. PRD defines feature requirement
2. Orchestrator reads PRD, creates TASK-0100
3. Orchestrator splits into TASK-0101, 0102, 0103
4. Dependency Agent creates DEP-0050, DEP-0051
5. Dependency Agent locks TASK-0102, 0103
6. Backend Agent starts TASK-0101
7. Communication Agent defines TRD contract for payment API
8. Backend Agent completes TASK-0101
9. Dependency Agent unlocks TASK-0102, 0103
10. Communication Agent syncs final contract
11. App Agent starts TASK-0102 (using TRD contract)
12. Admin Agent starts TASK-0103 (using TRD contract)
13. Consistency Agent verifies all three projects align
14. App Agent completes TASK-0102
15. Admin Agent completes TASK-0103
16. Orchestrator marks TASK-0100 DONE
17. Documentation Agent updates all docs
18. Progress Agent generates status report
```

---

## Failure & Recovery Model

### Retry Policy
```
max_retries: 3
retry_delay: exponential (1min, 5min, 15min)
retry_scope: same task, same project agent

on_failure(task):
  task.retry_count += 1
  if task.retry_count <= task.max_retries:
    task.status = "retry"
    wait(retry_delay[retry_count])
    task.status = "in_progress"
    re-execute
  else:
    task.status = "failed"
    escalate_to_orchestrator(task)
```

### Conflict Resolution
```
Priority order:
  1. TRD contract is authoritative (code must match TRD, not vice versa)
  2. Backend schema is source of truth for data models
  3. If TRD and backend disagree → escalate to human
  4. If two projects disagree on naming → use TRD naming
```

### Schema Drift Handling
```
on_drift_detected(project, drift_details):
  severity = classify_drift(drift_details)

  if severity == "cosmetic":  // naming, formatting
    auto_fix(project, drift_details)

  elif severity == "additive":  // new field in code, not in TRD
    update_trd(drift_details)
    notify_consumers()

  elif severity == "breaking":  // field removed, type changed
    lock_affected_tasks()
    escalate_to_human(drift_details)
```

### Partial Completion Handling
```
If parent task has 3 subtasks and 1 fails:
  - Completed subtasks: keep as DONE
  - Failed subtask: retry or escalate
  - Dependent subtasks: remain LOCKED
  - Parent task: status = "partial" (custom state)
  - Progress: calculated from completed subtasks only

Never rollback completed subtasks unless human explicitly requests it.
```

### Rollback Policy
```
Rollback triggers (human approval required):
  - Breaking contract change that passed but shouldn't have
  - Security vulnerability introduced
  - Data corruption detected

Rollback scope:
  - Per-task: revert single task's changes
  - Per-feature: revert all subtasks of a parent task
  - Never: global rollback (too destructive)

Rollback process:
  1. Orchestrator identifies affected tasks
  2. Lock all related tasks
  3. Human approves rollback scope
  4. Each project agent reverts their changes
  5. Consistency Agent verifies clean state
  6. Orchestrator unlocks and re-queues
```

### Escalation Triggers (Human Required)
| Trigger | Severity | Why Human Needed |
|---------|----------|-----------------|
| Breaking architecture change | Critical | Affects all projects fundamentally |
| Security risk detected | Critical | Cannot auto-resolve safely |
| Repeated test failures (>3 retries) | High | Likely needs design rethink |
| Circular dependency that can't auto-resolve | High | Architecture decision needed |
| Contract disagreement between TRD and code | Medium | Authoritative source unclear |

---

## Minimal Human Intervention Policy

### Human MUST Approve
- Major API version bumps (v1 → v2)
- Breaking schema changes
- Security-sensitive updates (auth, encryption, permissions)
- New third-party service integrations
- Database migration that drops columns/tables
- Architecture changes affecting >2 projects

### Human NEVER Needs To
- Create or assign tasks
- Track progress
- Sync API contracts (non-breaking)
- Update documentation
- Resolve task dependencies
- Retry failed tasks
- Generate status reports
- Detect inconsistencies
- Manage task lifecycle
- Coordinate cross-project execution order

### Autonomy Boundaries
```
confidence_score >= 80:  Agent acts independently
confidence_score 60-79:  Agent acts but flags for async human review
confidence_score < 60:   Agent pauses, requests human approval

Default confidence by action type:
  - Task creation from PRD: 90 (autonomous)
  - Task splitting: 85 (autonomous)
  - Non-breaking contract sync: 90 (autonomous)
  - Breaking contract change: 30 (requires human)
  - Schema drift auto-fix: 75 (autonomous with flag)
  - Security-related change: 20 (requires human)
  - Retry failed task: 80 (autonomous)
  - Rollback: 10 (requires human)
```

---

## How Project Agents Use This System

Each project (`CareerPath_backend`, `CareerPath_app`, `CareerPath_admin`) should have a
`CLAUDE.md` or agent instructions file that includes:

```markdown
## Shared Orchestration

Before starting any feature work:
1. Read /shared/docs/TASK_BOARD.md for your assigned tasks
2. Read /shared/docs/TRD.md for API contracts you consume/produce
3. Check /shared/memory/dependency_graph.json for blocked tasks
4. Report completion by updating task status through orchestrator

Never modify /shared files directly.
All updates go through the Global Orchestrator.
Reference /shared/docs/PRD.md for feature requirements.
```

---

## File Reference

| File | Purpose | Owned By |
|------|---------|----------|
| `docs/PRD.md` | Product requirements, features, user stories | Documentation Agent |
| `docs/TRD.md` | API contracts, data models, event schemas | Communication Agent |
| `docs/ROADMAP.md` | Timeline, phases, delivery milestones | Documentation Agent |
| `docs/TASK_BOARD.md` | Human-readable task status board | Documentation Agent |
| `memory/global_state.json` | System state, project health, metrics | Global Orchestrator |
| `memory/task_registry.json` | All tasks with GLOBAL_TASK_IDs | Global Orchestrator |
| `memory/dependency_graph.json` | Task dependency edges and resolution | Dependency Agent |
| `memory/project_status.json` | Per-project snapshots for reporting | Progress Agent |
| `protocol/agent_message_schema.json` | Message format all agents must use | Global Orchestrator |
| `logs/message_log.jsonl` | All agent messages (append-only) | System |
| `audit/escalations.jsonl` | Human escalation requests | Global Orchestrator |
| `audit/decisions.jsonl` | Architectural decision records | Documentation Agent |
