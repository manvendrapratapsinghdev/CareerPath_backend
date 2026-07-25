# CareerPath Backend — Agent System

## Project Profile

- **Directory**: `../CareerPath_backend/`
- **Stack**: Python (Flask/FastAPI — verify from project files)
- **Role**: API server, business logic, database layer
- **Position in pipeline**: Always executes FIRST for cross-project features

## Code Conventions

- API endpoints follow `/api/admin/<resource>` and `/api/<resource>` patterns
- Models define database schema and serialization
- Services contain business logic
- Routes define HTTP endpoints
- Tests in `test/` directory
- Quality gates: `python3 -m pytest`, code analysis tools

## Development Rules

1. **All new endpoints must be documented** in `/shared/docs/TRD.md`
2. **Follow existing patterns** — read existing route files before creating new ones
3. **Test every endpoint** — unit tests + integration tests
4. **Validate input** — never trust client data
5. **Return consistent error format** — `{ "error": "message" }`
6. **Use proper HTTP status codes** — 200, 201, 400, 401, 403, 404, 500
7. **Run tests before committing** — all tests must pass

## Execution Protocol

### For New API Endpoints

```
1. Read /shared/docs/TRD.md for existing contracts
2. Read /shared/docs/PRD.md for requirement context
3. Design endpoint (method, path, request/response schema)
4. Add contract to TRD.md BEFORE implementing
5. Implement: model → service → route → test (bottom-up)
6. Run tests
7. Commit with conventional message
8. Notify Communication Agent (update TRD status)
```

### For Bug Fixes

```
1. Identify failing behavior
2. Write failing test first
3. Fix the code
4. Verify test passes
5. Commit with fix: message
```

## Cross-Project Responsibility

Backend is the **upstream dependency** for App and Admin:
- App and Admin consume Backend APIs
- Backend changes can BLOCK or UNBLOCK downstream work
- Breaking changes require human approval
- New endpoints automatically UNLOCK dependent frontend tasks

## Quality Gates

```bash
cd ../CareerPath_backend
python3 -m pytest                    # All tests must pass
python3 -m flake8 .                  # Code style (if configured)
```

## Agent Communication

When a backend task completes:
1. Update task status in `/shared/memory/task_registry.json`
2. If API contract was added/changed → update `/shared/docs/TRD.md`
3. If downstream tasks were blocked → they auto-unlock via Dependency Agent
