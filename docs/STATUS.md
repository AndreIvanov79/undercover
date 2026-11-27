# Status

The pilot is being built from `docs/PLAN.md`. Phases 1 to 5 of 6 are done. Phase 6, the whole queue, is waiting on a full agent run: the free route allows 50 model requests a day, which covered 11 of the 25 claims on 2026-11-27.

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

The agent uses `openai/gpt-6-luna` on OpenRouter by default and needs `OPENROUTER_API_KEY` in `.env`. Other models are set in `.env`:

- Free route: `MODEL_NAME=openrouter/free`
- Another OpenAI-compatible server, such as a local one: `MODEL_NAME=gemma4-e4b-ov` and `MODEL_BASE_URL=http://127.0.0.1:8336/v3`. It must support tool calls (OpenVINO Model Server needs `--tool_parser gemma4`). The OpenRouter key is not sent to it.

A run that stops on a model error leaves its claim in progress. Run that claim again by id, then run `uv run -m agent` for the claims still waiting. Do not reset in between.
