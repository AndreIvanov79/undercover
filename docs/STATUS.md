# Status

The pilot is being built from `docs/PLAN.md`. Phase 1 of 6 is done.

- `backend/`: SQLite seeded from `data/`, with the read operations
- `agent/`: still the hello-world skeleton
- `dashboard/` and `e2e/`: still the hello-world skeleton

## Commands

- `uv run -m backend.reset`: put the data back to the start
- `npm run dev`: start the backend (port 8000) and the dashboard (port 5173)
- `npm run check`: run every check
