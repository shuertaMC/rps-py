# rps-py

A small Rock-Paper-Scissors game API built with FastAPI.

## Install

```bash
pip install -r requirements.txt
```

## Run

```bash
uvicorn main:app
```

The API listens on http://127.0.0.1:8000 (interactive docs at `/docs`).

## Endpoints

- `POST /games` — create a new game; returns `201` with the game (`id`, `status`, moves, `winner`, `created_at`).
- `POST /games/{id}/moves` — record a move. Body: `{"player": 1 | 2, "choice": "rock" | "paper" | "scissors"}`.
  Returns the updated game; once both players have moved the game is `complete` and `winner` is `player1`, `player2` or `draw`.
  Responds `404` for an unknown game and `422` for invalid input or a repeated/finished move.

```bash
curl -X POST http://127.0.0.1:8000/games
curl -X POST http://127.0.0.1:8000/games/<id>/moves -H 'Content-Type: application/json' -d '{"player":1,"choice":"rock"}'
```

## Storage

Games are persisted as JSON in `var/data/games.json` (created on first write and git-ignored).
