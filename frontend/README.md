# Recruit Studio frontend

React 19 + Vite. Source files are grouped by responsibility:

- `src/components/landing`: public landing page sections
- `src/components/layout`: navigation and workspace shell
- `src/components/workflow`: JD criteria and CV intake steps
- `src/components/workspace`: JD, candidate, evidence and interview panels
- `src/components/ui`: shared buttons, dialogs and table primitives
- `src/pages`: route-level screens
- `src/context`: shared state loaded from the backend API
- `src/services`: backend API and IndexedDB draft files
- `src/styles`: design tokens, landing and workspace styles

## Run

From `frontend/`:

```bash
npm ci
npm run dev
```

The Vite dev server proxies `/api` and `/health` to FastAPI on `127.0.0.1:8000`.
Open the Vite URL for development. To serve React from FastAPI at port 8000, run `npm run build` first; the API serves `frontend/dist/index.html` and `/static/dist/*`. Docker builds the bundle automatically.

The landing page is `/`. The workspace starts at `/dashboard`. Open the profile/settings control and enter an HR API token to load workspace data. The token is kept in `sessionStorage`; it is never included in the bundle. Without a token, the workspace asks you to connect. Backend errors are shown directly; the UI does not substitute example candidates or scores.
