# Status

The pilot is being built from `docs/PLAN.md`. Phases 1 and 2 of 6 are done.

- `backend/`: SQLite seeded from `data/`, with the API for reading claims, deciding, paying and signing off
- `agent/`: still the hello-world skeleton
- `dashboard/` and `e2e/`: still the hello-world skeleton

## Commands

- `uv run -m backend.reset`: put the data back to the start
- `npm run dev`: start the backend (port 8000) and the dashboard (port 5173)
- `npm run check`: run every check
