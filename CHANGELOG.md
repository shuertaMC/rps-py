# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- `POST /games` creates a new game and returns it with HTTP status `201`. A game has an `id`, `player1_move`, `player2_move`, `status` (starts as `waiting`), `winner` and `created_at`.
- `POST /games/{game_id}/moves` records a move. The request body takes `player` (`1` or `2`) and `choice` (`rock`, `paper` or `scissors`).
- Winner resolution: once both players have moved, the game becomes `complete` and `winner` is set to `player1`, `player2` or `draw` (rock beats scissors, scissors beats paper, paper beats rock).
- JSON file persistence of games in `var/data/games.json`, created on demand.
- Error handling for moves:
  - `404` when the game does not exist.
  - `422` for invalid input (player not 1 or 2, invalid choice, game already complete, or player already moved).
  - `500` for unexpected errors.
- Environment configuration loaded from a `.env` file via `python-dotenv`.
