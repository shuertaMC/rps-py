"""Pure game rules."""

from __future__ import annotations

from rps.enums import Choice, Winner

_BEATS: dict[Choice, Choice] = {
    Choice.ROCK: Choice.SCISSORS,
    Choice.SCISSORS: Choice.PAPER,
    Choice.PAPER: Choice.ROCK,
}


def determine_winner(p1: Choice, p2: Choice) -> Winner:
    """Return the outcome of ``p1`` playing against ``p2``."""
    if p1 == p2:
        return Winner.DRAW
    return Winner.PLAYER1 if _BEATS[p1] == p2 else Winner.PLAYER2
