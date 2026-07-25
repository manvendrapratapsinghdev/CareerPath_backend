# CareerPath — Global Multi-Project Orchestration System

> Run all three projects from this single shared directory.
> This is the master CLAUDE.md that coordinates CareerPath Backend, App, and Admin.

---

## Project Map

| Project | Directory | Stack | Agent Config |
|---------|-----------|-------|--------------|
| **Backend** | `../CareerPath_backend/` | Python/Flask | `.claude/agents/backend/` |
| **App** | `../CareerPath_app/` | Flutter/Dart | `.claude/agents/app/` |
| **Admin** | `../CareerPath_admin/` | Next.js/React | `.claude/agents/admin/` |

## How This Works

This `/shared` directory is the **single control plane** for all three projects:

1. **All agent definitions live here** — `.claude/agents/{backend,app,admin}/`
2. **All requirements live here** — `docs/PRD.md`
3. **All API contracts live here** — `docs/TRD.md`
4. **All task tracking lives here** — `docs/TASK_BOARD.md` + `memory/task_registry.json`
5. **All coordination logic lives here** — `orchestrator/global_orchestrator.md`

Project directories contain only code — no agent configs, no requirements docs.

---

## Global Execution Protocol

### When given a feature request:

```
1. Read docs/PRD.md → understand requirement context
2. Read docs/TRD.md → understand current API contracts
3. Read docs/TASK_BOARD.md → check for conflicts/existing work
4. Determine which projects are affected
5. Create GLOBAL_TASK_ID in memory/task_registry.json
6. Split into per-project subtasks with dependencies
7. Execute in dependency order:
   a. Backend first (if API changes needed)
   b. App + Admin in parallel (once backend is ready)
8. Update docs/TASK_BOARD.md after each completion
9. Run consistency checks across projects
```

### Per-Project Execution

When working on a specific project, use that project's agent pipeline:

**Backend** (`../CareerPath_backend/`):
- Use agents in `.claude/agents/backend/`
- Working dir: `../CareerPath_backend/`
- Quality gates: `python3 -m pytest`, `python3 -m flake8`

**App** (`../CareerPath_app/`):
- Use agents in `.claude/agents/app/`
- Working dir: `../CareerPath_app/`
- Quality gates: `flutter analyze`, `flutter test`
- Workflow: Requirements → Design → Implementation → Testing → Git

**Admin** (`../CareerPath_admin/`):
- Use agents in `.claude/agents/admin/`
- Working dir: `../CareerPath_admin/`
- Quality gates: `npx tsc --noEmit`, `npx next build`
- Workflow: Requirement Interpreter → Architecture Validator → Code Generator → Review/QA → Git

---

## Cross-Project Rules

### API Contract First
- Before implementing any feature that crosses project boundaries:
  1. Define the API contract in `docs/TRD.md`
  2. Implement backend endpoint first
  3. Then implement consumers (app, admin)

### No Direct Cross-Modification
- Never modify `CareerPath_backend/` code while working on an admin task (or vice versa)
- All cross-project coordination goes through this shared layer
- If a feature needs changes in multiple projects, create separate subtasks per project

### Dependency Order
```
Backend API → [App Integration, Admin Integration] (parallel)
TRD Contract → All implementations
PRD Requirement → All tasks
```

### Breaking Changes
- Any API change that breaks existing consumers: STOP, escalate to human
- Non-breaking additions: auto-propagate via Communication Agent workflow
- Version bumps in TRD: follow semver (MAJOR = human approval, MINOR = auto)

---

## Shared Agents (6 Global Agents)

Defined in `orchestrator/global_orchestrator.md`:

| Agent | Role |
|-------|------|
| Global Orchestrator | Central brain — task lifecycle, state, dependencies |
| Communication Agent | API contract sync, drift detection |
| Documentation Agent | PRD/TRD/ROADMAP/TASK_BOARD maintenance |
| Dependency Graph Agent | Lock/unlock tasks based on dependency resolution |
| Consistency Agent | Schema drift, duplicate detection, naming alignment |
| Progress Agent | Completion tracking, health scoring, reporting |

---

## Project-Specific Agents

### Backend Agents (`.claude/agents/backend/`)
| Agent | File | Purpose |
|-------|------|---------|
| System | `system.md` | Architecture, conventions, execution protocol |

### App Agents (`.claude/agents/app/`)
| Agent | File | Purpose |
|-------|------|---------|
| System | `system.md` | Multi-agent architecture and execution protocol |
| Feature | `feature.md` | 5-phase feature development workflow |
| Review | `review.md` | Code quality checklist |
| Refactor | `refactor.md` | Widget/service extraction, cleanup |

### Admin Agents (`.claude/agents/admin/`)
| Agent | File | Purpose |
|-------|------|---------|
| Orchestrator | `orchestrator.md` | 5-phase pipeline coordinator |
| Requirement Interpreter | `requirement-interpreter.md` | Natural language → UI_SPEC |
| Architecture Validator | `architecture-validator.md` | 10-point validation checklist |
| Code Generator | `code-generator.md` | Production code from validated spec |
| Review & QA | `review-qa.md` | 9-category automated QA |
| Git Agent | `git-agent.md` | Branching, commits, PRs |
| Safety Rules | `safety-rules.md` | 30 absolute rules |
| Execution Example | `EXECUTION_EXAMPLE.md` | End-to-end walkthrough |

### Admin Templates (`.claude/templates/admin/`)
| Template | File | Purpose |
|----------|------|---------|
| CRUD Page | `crud-page.tsx.template` | Management page boilerplate |
| Form Component | `form-component.tsx.template` | Form component boilerplate |
| Custom Hook | `custom-hook.ts.template` | Data-fetching hook boilerplate |

---

## File Reference

### Coordination Layer
| File | Purpose |
|------|---------|
| `CLAUDE.md` | This file — master orchestration guide |
| `orchestrator/global_orchestrator.md` | Full agent system design |
| `protocol/agent_message_schema.json` | Message format for agent communication |
| `docs/PRD.md` | Product requirements (single source of truth) |
| `docs/TRD.md` | Technical/API contracts (single source of truth) |
| `docs/ROADMAP.md` | Phased delivery timeline |
| `docs/TASK_BOARD.md` | Global task status board |
| `memory/global_state.json` | System state and metrics |
| `memory/task_registry.json` | All tasks with GLOBAL_TASK_IDs |
| `memory/dependency_graph.json` | Task dependency graph |
| `memory/project_status.json` | Per-project health snapshots |
| `logs/message_log.jsonl` | Agent message audit trail |
| `audit/escalations.jsonl` | Human escalation requests |
| `audit/decisions.jsonl` | Architectural decision records |

---

## Escalation Policy

Human approval required ONLY for:
- Breaking API changes (MAJOR version bumps)
- Security-sensitive changes (auth, encryption, permissions)
- Architecture changes affecting 2+ projects
- Database migrations that drop data
- New third-party service integrations
- Repeated failures after 3 retries

Everything else is autonomous.

---

## Quick Start

To implement a cross-project feature from this directory:
1. Read `docs/PRD.md` for the requirement
2. Read `docs/TRD.md` for existing contracts
3. Read `orchestrator/global_orchestrator.md` for the full execution model
4. Follow the Global Execution Protocol above
