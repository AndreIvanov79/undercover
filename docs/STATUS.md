# Status

The pilot is being built from `docs/PLAN.md`. Phases 1 to 5 of 6 are done.

- `backend/`: SQLite seeded from `data/`, with the API for reading claims, deciding, paying and signing off
- `agent/`: the UnderCover Agent, which works claims through the API
- `dashboard/`: each claim in full, the agent's steps as it works, sign-off, the queue and the instructions
- `e2e/`: from the queue to a claim, live steps and sign-off, on their own ports and database

## Commands

- `npm run dev`: start the backend (port 8000) and the dashboard (port 5173)
- `uv run -m agent`: work every waiting claim in queue order (the backend must be running)
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.reset`: put the data back to the start
- `npm run check`: run every check
- `npm run e2e`: run the end-to-end tests only

The agent needs `OPENROUTER_API_KEY` in `.env`. Set `MODEL_NAME=openrouter/free` there for the free route.
