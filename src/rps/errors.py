"""Domain errors raised by the service layer."""

from __future__ import annotations

from rps.enums import Choice


class DomainError(Exception):
    """Base class for all domain errors."""


class GameNotFound(DomainError):
    def __init__(self, game_id: str) -> None:
        super().__init__(f"Game {game_id!r} not found")
        self.game_id = game_id


class InvalidPlayer(DomainError):
    def __init__(self) -> None:
        super().__init__("Player must be 1 or 2")


class InvalidChoice(DomainError):
    def __init__(self) -> None:
        options = ", ".join(sorted(c.value for c in Choice))
        super().__init__(f"Choice must be one of: {options}")


class MoveAlreadyMade(DomainError):
    def __init__(self, player: int) -> None:
        super().__init__(f"Player {player} has already made a move")
        self.player = player


class GameComplete(DomainError):
    def __init__(self) -> None:
        super().__init__("Game is already complete")
