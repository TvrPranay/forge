# Frontend (Next.js 16, React 19, TypeScript)
- `app/` URL routing only. `/` is a server route that fills the approved homepage with backend content.
- `ui/` pages, layouts, components, styles. `data/` API client, services, types.
- `public/site/` approved homepage styles, animation script and assets.

    npm ci
    npm run dev          # needs BACKEND_URL=http://localhost:8000, or FORGE_DEMO_MODE=true for sample data
    npm run lint && npm run typecheck && npm test && npm run build

`/api/*` is proxied to Django so cookies stay first-party. `/api/v1/internal/*` is blocked here.
Redirects in the UI are a convenience only; the API enforces every permission.
