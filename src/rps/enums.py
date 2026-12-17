"""Enumerations for choices, game status and winners."""

from __future__ import annotations

from enum import StrEnum


class Choice(StrEnum):
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"


class Status(StrEnum):
    WAITING = "waiting"
    COMPLETE = "complete"


class Winner(StrEnum):
    PLAYER1 = "player1"
    PLAYER2 = "player2"
    DRAW = "draw"
