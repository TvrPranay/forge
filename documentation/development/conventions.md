# Development conventions
- **Code:** TypeScript strict; Python with type hints, 4 spaces. Keep views thin; logic in services.
- **Process:** `lifecycle.md`. **Design rules:** `../architecture/system-design.md`; tests enforce the dependency rules.
- **Names:** React components `PascalCase.tsx`; other TS `camelCase.ts`; Python `snake_case`;
  classes `PascalCase`; env vars `UPPER_SNAKE`.
- **Ownership:** `ui/` presentation, `data/` server communication, `apps/<domain>` business rules,
  `ai-agent/` analysis. No database access or business rules in the frontend.
- **Errors:** raise DRF exceptions; the handler shapes them. Frontend catches `ApiError`.
  Never show internal messages to users.
- **Migrations:** commit them, never edit an applied one, review SQL for large tables,
  separate schema and data migrations.
- **Git:** `main` stays releasable; `feature/…`, `fix/…` branches; small commits; no secrets.
