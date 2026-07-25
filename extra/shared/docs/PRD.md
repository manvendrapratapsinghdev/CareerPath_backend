# Product Requirements Document — CareerPath Platform

> Single source of truth for all product requirements across projects.
> Every feature, user story, and acceptance criteria lives here.
> Project-specific agents reference this — never duplicate requirements locally.

---

## 1. Product Overview

**Product:** CareerPath — AI-powered career guidance and job matching platform

**Projects:**
| Project | Directory | Role |
|---------|-----------|------|
| CareerPath App | `CareerPath_app` | Flutter mobile/web client for end users |
| CareerPath Admin | `CareerPath_admin` | Admin panel for platform management |
| CareerPath Backend | `CareerPath_backend` | API server, business logic, data layer |

---

## 2. Feature Registry

> Each feature gets a unique PRD_ID. Cross-project features reference the same PRD_ID.

### Format

```
PRD-<NNNN>: <Feature Name>
  Priority: P0 | P1 | P2 | P3
  Status: proposed | approved | in-progress | completed | deprecated
  Projects: [backend, app, admin]
  Dependencies: [PRD-XXXX, ...]
  User Stories:
    - As a <role>, I want <goal>, so that <benefit>
  Acceptance Criteria:
    - [ ] <criterion>
  API Contracts: [TRD section reference]
```

### Active Features

<!-- Add features below using the format above -->

---

## 3. User Roles

| Role | Description | Projects |
|------|-------------|----------|
| Job Seeker | End user seeking career guidance | App |
| Employer | Posts jobs, reviews candidates | App, Admin |
| Admin | Platform operator | Admin |
| System | Automated processes | Backend |

---

## 4. Non-Functional Requirements

| Requirement | Target | Owner |
|-------------|--------|-------|
| API Response Time | < 200ms p95 | Backend |
| App Cold Start | < 3s | App |
| Uptime | 99.9% | Backend |
| Admin Page Load | < 1s | Admin |

---

## 5. Change Log

| Date | PRD_ID | Change | Author |
|------|--------|--------|--------|
| 2026-03-26 | — | Initial PRD created | Orchestrator |
