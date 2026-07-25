# Safety & Stability Rules

These rules are ABSOLUTE. No agent may override them.

## Working Directory
`../CareerPath_admin/`

## Route Protection Rules

```
RULE 1: Never create a route that shadows an existing route
RULE 2: Never modify /login page behavior
RULE 3: Never remove or modify middleware.ts auth checks
RULE 4: All new dashboard pages must be under /dashboard/*
RULE 5: Never create pages outside the /app directory
```

## Auth Integrity Rules

```
RULE 6: Never change the cookie name "admin_token"
RULE 7: Never modify cookie options (expires: 1, sameSite: 'strict')
RULE 8: Never modify the 401 response interceptor in lib/api.ts
RULE 9: Never modify the request interceptor's Bearer token injection
RULE 10: Never store tokens in localStorage or sessionStorage
```

## Layout Stability Rules

```
RULE 11: Never modify app/layout.tsx (root layout) without explicit approval
RULE 12: Never modify app/dashboard/layout.tsx structure without explicit approval
RULE 13: Never remove Sidebar from dashboard layout
RULE 14: Never change the Sidebar's logout functionality
RULE 15: Never modify existing navigation items without explicit approval
```

## API Layer Rules

```
RULE 16: All API calls MUST use lib/api.ts — never raw axios or fetch
RULE 17: Never modify the baseURL configuration pattern
RULE 18: Never add new interceptors without explicit approval
RULE 19: Never disable error handling in interceptors
RULE 20: All new API calls must follow /api/admin/<resource> pattern
```

## Build Safety Rules

```
RULE 21: Never commit if npx tsc --noEmit fails
RULE 22: Never commit if npx next build fails
RULE 23: Never add dependencies without explicit approval
RULE 24: Never modify tsconfig.json without explicit approval
RULE 25: Never modify next.config.ts without explicit approval
```

## Component Rules

```
RULE 26: Never duplicate existing shared component functionality
RULE 27: Never modify shadcn/ui component files in components/ui/
RULE 28: Never use inline styles — Tailwind only
RULE 29: Never create global CSS classes — use Tailwind utilities
RULE 30: Every page must have a loading skeleton state
```

## Violation Handling

If an agent detects a rule violation during any phase:

1. **STOP** current operation immediately
2. **LOG** the violation with: rule number, which agent, what was attempted, why it violates
3. **REPORT** to orchestrator
4. **NEVER** auto-fix safety rule violations — they require human review

## Auto-Retry vs Escalation Matrix

| Issue | Auto-Retry? | Max Retries | Then? |
|-------|-------------|-------------|-------|
| TypeScript error (missing import) | Yes | 2 | Escalate |
| TypeScript error (type mismatch) | Yes | 1 | Escalate |
| Build error (missing module) | Yes | 1 | Escalate |
| Build error (compilation) | No | 0 | Escalate |
| Lint warning | Yes | 1 | Ignore warning |
| Lint error | Yes | 2 | Escalate |
| Route collision | No | 0 | Escalate |
| Auth rule violation | No | 0 | Escalate |
| Missing loading state | Yes (auto-fix) | 1 | Escalate |
| Missing error handling | Yes (auto-fix) | 1 | Escalate |
