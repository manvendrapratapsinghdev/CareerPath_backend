# Technical Requirements Document — CareerPath Platform

> Single source of truth for all API contracts, data models, and technical interfaces.
> The Communication Agent updates this when schemas change.
> All three projects must conform to contracts defined here.

---

## 1. API Contract Registry

> Every endpoint shared between projects is registered here with its schema version.

### Format

```
TRD-API-<NNNN>: <Endpoint Name>
  Method: GET | POST | PUT | PATCH | DELETE
  Path: /api/v<N>/<resource>
  Schema Version: <semver>
  Owner: backend
  Consumers: [app, admin]
  Request Schema: { ... }
  Response Schema: { ... }
  Error Codes: { ... }
  Related PRD: PRD-<NNNN>
  Status: draft | active | deprecated
```

### Active Contracts

<!-- Add API contracts below -->

---

## 2. Data Models

> Canonical data model definitions. Projects must not define conflicting models.

### Format

```
TRD-MODEL-<NNNN>: <Model Name>
  Version: <semver>
  Fields:
    - name: <type> [required|optional] — <description>
  Used By: [backend, app, admin]
  Related PRD: PRD-<NNNN>
```

### Active Models

<!-- Add data models below -->

---

## 3. Event / Message Contracts

> For any async communication (webhooks, push notifications, etc.)

### Format

```
TRD-EVENT-<NNNN>: <Event Name>
  Version: <semver>
  Producer: backend
  Consumers: [app, admin]
  Payload Schema: { ... }
  Trigger: <when this event fires>
```

### Active Events

<!-- Add event contracts below -->

---

## 4. Versioning Policy

- API versions use semantic versioning: `MAJOR.MINOR.PATCH`
- **MAJOR**: Breaking changes — requires human approval
- **MINOR**: Additive changes — auto-propagated by Communication Agent
- **PATCH**: Bug fixes — no contract update needed
- All consumers must pin to a specific MAJOR version
- Deprecation window: 2 sprints minimum before removal

---

## 5. Contract Change Log

| Date | TRD_ID | Change | Breaking | Version | Author |
|------|--------|--------|----------|---------|--------|
| 2026-03-26 | — | Initial TRD created | No | — | Orchestrator |
