# Status

The pilot is being built from `docs/PLAN.md`. Phases 1 to 3 of 6 are done.

- `backend/`: SQLite seeded from `data/`, with the API for reading claims, deciding, paying and signing off
- `agent/`: the UnderCover Agent, which works claims through the API
- `dashboard/` and `e2e/`: still the hello-world skeleton

## Commands

- `npm run dev`: start the backend (port 8000) and the dashboard (port 5173)
- `uv run -m agent`: work every waiting claim in queue order (the backend must be running)
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.reset`: put the data back to the start
- `npm run check`: run every check

The agent needs `OPENROUTER_API_KEY` in `.env`. Set `MODEL_NAME=openrouter/free` there for the free route.
