# Execution Example: "Add user management page"

This document shows the complete end-to-end flow of implementing a feature using the multi-agent system.

## Working Directory
`../CareerPath_admin/`

---

## Step 1: User Request

```
"Add a user management page where admins can see all users, create new users, edit existing users, and delete users. Each user has a name, email, role (admin/editor/viewer), and status (active/inactive)."
```

## Step 2: Orchestrator Initializes

```
ORCHESTRATOR_STATE = {
  current_task: "Add user management page",
  phase: "interpret",
  status: "running",
  retry_count: 0,
  escalation_needed: false
}
```

## Step 3: Requirement Interpreter Output

Produces UI_SPEC with:
- Page: `/dashboard/users` (crud_page)
- Components: UserForm (feature-local)
- Types: User interface in lib/types.ts
- API: GET/POST/PUT/DELETE `/api/admin/users`
- Sidebar: Add "Users" with Users icon
- Backend dependencies: CRUD endpoints + role enum

## Step 4: Architecture Validator

All 10 checks PASS:
- `/dashboard/users` no route collision
- CrudModal + ConfirmDialog reuse validated
- Route under `/dashboard/*` (auth protected)
- API calls use lib/api.ts pattern

## Step 5: Code Generator Creates Files

1. `lib/types.ts` — append User interface
2. `app/dashboard/users/components/UserForm.tsx` — form component
3. `app/dashboard/users/page.tsx` — full CRUD page
4. `components/Sidebar.tsx` — add Users nav item

## Step 6: QA Agent Results

```
QA_REPORT = {
  status: "PASSED",
  checks: { typescript: "PASS", build: "PASS", security: "PASS", patterns: "PASS" },
  warnings: ["Backend endpoints /api/admin/users do not exist yet"]
}
```

## Step 7: Git Agent Actions

```bash
git checkout -b feat/user-management
git add lib/types.ts app/dashboard/users/ components/Sidebar.tsx
git commit -m "feat(users): add user management page with CRUD operations"
```

## Step 8: Final Output

```
Feature "user-management" implemented successfully.

Created:
  - app/dashboard/users/page.tsx (CRUD page)
  - app/dashboard/users/components/UserForm.tsx (form component)

Modified:
  - lib/types.ts (added User interface)
  - components/Sidebar.tsx (added Users nav item)

Branch: feat/user-management
Route: /dashboard/users

Note: Backend endpoints /api/admin/users need to be created.
```

---

## Failure Scenario

If `npx tsc --noEmit` fails with missing type:
1. QA agent detects missing type export/import
2. Auto-fixes the import
3. Re-runs tsc
4. If passes → continue to git
5. If fails again → escalate to user
