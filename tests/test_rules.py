from __future__ import annotations

import pytest

from rps.enums import Choice, Winner
from rps.rules import determine_winner

R, P, S = Choice.ROCK, Choice.PAPER, Choice.SCISSORS


@pytest.mark.parametrize(
    ("p1", "p2", "expected"),
    [
        (R, R, Winner.DRAW),
        (R, P, Winner.PLAYER2),
        (R, S, Winner.PLAYER1),
        (P, R, Winner.PLAYER1),
        (P, P, Winner.DRAW),
        (P, S, Winner.PLAYER2),
        (S, R, Winner.PLAYER2),
        (S, P, Winner.PLAYER1),
        (S, S, Winner.DRAW),
    ],
)
def test_determine_winner(p1: Choice, p2: Choice, expected: Winner) -> None:
    assert determine_winner(p1, p2) == expected
