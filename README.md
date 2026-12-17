# rps-py

Typed, modular FastAPI rock-paper-scissors service.

## Setup

    uv sync

## Run

    uv run uvicorn rps.main:app

Endpoints: `GET /health`, `POST /games`, `POST /games/{id}/moves`.

Configuration via environment variables or `.env`:

- `RPS_DATA_PATH`: path of the JSON storage file (default `var/data/games.json`).

## Development

    uv run pytest --cov
    uv run mypy src tests
    uv run ruff check .

// uc39-edit-1
