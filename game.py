"""Правила піддавків. Індекс 0 відповідає a8, 63 – h1."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import lru_cache

from contracts import check, contract, new_contract

WHITE, BLACK, DRAW = 1, -1, 0
DIRECTIONS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
START = tuple(
    (BLACK if i < 24 else WHITE if i >= 40 else 0) if (i // 8 + i % 8) % 2 else 0 for i in range(64)
)


def is_square(x):
    return type(x) is int and 0 <= x < 64 and (x // 8 + x % 8) % 2 == 1


def board_ok(board):
    return (
        type(board) is tuple
        and len(board) == 64
        and all(
            type(v) is int and -2 <= v <= 2 and (not v or is_square(i)) for i, v in enumerate(board)
        )
        and all(sum(v * side > 0 for v in board) <= 12 for side in (WHITE, BLACK))
        and WHITE not in board[:8]
        and BLACK not in board[56:]
    )


new_contract("dark_square", is_square)
new_contract("game_board", board_ok)
new_contract("player_side", lambda v: type(v) is int and v in (WHITE, BLACK))
new_contract("optional_square", lambda v: v is None or is_square(v))
new_contract("required", lambda v: v is True)


@dataclass(frozen=True)
class Step:
    """Один діагональний перехід. victim – індекс знятої шашки."""

    start: int
    end: int
    victim: int | None = None

    @contract(returns="None")
    def __post_init__(self):
        check("dark_square", self.start)
        check("dark_square", self.end)
        check("optional_square", self.victim)
        r, c = divmod(self.start, 8)
        dr, dc = self.end // 8 - r, self.end % 8 - c
        check("required", abs(dr) == abs(dc) > 0)
        if self.victim is not None:
            vr, vc = self.victim // 8 - r, self.victim % 8 - c
            check("required", 0 < abs(vr) < abs(dr) and vr * dr > 0 and vr * dc == vc * dr)


new_contract("game_step", lambda m: isinstance(m, Step))
new_contract(
    "move_options",
    lambda ms: (
        type(ms) is tuple
        and all(isinstance(m, Step) for m in ms)
        and len(set(ms)) == len(ms)
        and len({m.victim is None for m in ms}) <= 1
    ),
)


@dataclass(frozen=True)
class Position:
    board: tuple = START
    side: int = WHITE
    forced: int | None = None
    blocked: tuple = ()

    @contract(returns="None")
    def __post_init__(self):
        check("game_board", self.board)
        check("player_side", self.side)
        check("optional_square", self.forced)
        check(
            "required",
            type(self.blocked) is tuple
            and all(is_square(i) and self.board[i] == 0 for i in self.blocked)
            and len(set(self.blocked)) == len(self.blocked) <= 12,
        )
        check("required", (self.forced is not None) == bool(self.blocked))
        if self.forced is not None:
            check(
                "required",
                self.board[self.forced] * self.side > 0
                and bool(_options(self.board, self.side, self.forced, self.blocked)),
            )


new_contract("position_ok", lambda p: isinstance(p, Position))


@contract(square="dark_square", returns="str[2]")
def notation(square):
    return "abcdefgh"[square % 8] + str(8 - square // 8)


@lru_cache(maxsize=4096)
@contract(
    board="game_board",
    side="player_side",
    forced="optional_square",
    blocked="tuple",
    returns="move_options",
)
def _options(board, side, forced, blocked):
    """Перегляд променів. Збиті за цей хід шашки блокують повторний прохід."""
    captures, quiet = [], []
    for src in (forced,) if forced is not None else range(64):
        v = board[src]
        if v * side <= 0:
            continue
        king = abs(v) == 2
        for dr, dc in DIRECTIONS:
            r, c = divmod(src, 8)
            victim = None
            while True:
                r, c = r + dr, c + dc
                if not (0 <= r < 8 and 0 <= c < 8):
                    break
                dst = r * 8 + c
                if dst in blocked or board[dst] * side > 0:
                    break
                if board[dst]:
                    if victim is not None:
                        break
                    victim = dst
                else:
                    if victim is not None:
                        captures.append(Step(src, dst, victim))
                    elif forced is None and (king or dr == -side):
                        quiet.append(Step(src, dst))
                    if not king:
                        break
    return tuple(captures or quiet)


class Rules(ABC):
    """Контракт інтерфейсу: позиція незмінна, крок належить множині дозволених."""

    @abstractmethod
    def legal(self, position: Position) -> tuple:
        """Повернути всі дозволені кроки. Взяття має пріоритет."""

    @abstractmethod
    def apply(self, position: Position, step: Step) -> Position:
        """Побудувати нову коректну позицію після одного дозволеного кроку."""


def transition_ok(data):
    old, step, new = data
    a, b, v = step.start, step.end, step.victim
    moving = old.board[a]
    expected = 2 * old.side if b // 8 == (0 if old.side == WHITE else 7) else moving
    if old.board[b] or moving * old.side <= 0 or new.board[a] or new.board[b] != expected:
        return False
    if v is not None and (old.board[v] * old.side >= 0 or new.board[v]):
        return False
    if any(old.board[i] != new.board[i] for i in range(64) if i not in (a, b, v)):
        return False
    blocked = old.blocked + (v,) if v is not None else ()
    more = v is not None and bool(_options(new.board, old.side, b, blocked))
    return (new.side, new.forced, new.blocked) == (
        (old.side, b, blocked) if more else (-old.side, None, ())
    )


new_contract("transition_ok", transition_ok)


class Giveaway(Rules):
    @contract(position="position_ok", returns="move_options")
    def legal(self, position):
        moves = _options(position.board, position.side, position.forced, position.blocked)
        check(
            "required",
            all(
                position.board[m.start] * position.side > 0
                and not position.board[m.end]
                and m.end not in position.blocked
                and (position.forced is None or m.start == position.forced)
                for m in moves
            ),
        )
        return moves

    @contract(position="position_ok", step="game_step", returns="position_ok")
    def apply(self, position, step):
        check("required", step in self.legal(position))
        pieces = list(position.board)
        side = position.side
        value = pieces[step.start]
        pieces[step.start] = 0
        if step.end // 8 == (0 if side == WHITE else 7):
            value = side * 2
        pieces[step.end] = value
        if step.victim is not None:
            pieces[step.victim] = 0
        board = tuple(pieces)
        blocked = position.blocked + (step.victim,)
        if step.victim is not None and _options(board, side, step.end, blocked):
            result = Position(board, side, step.end, blocked)
        else:
            result = Position(board, -side)
        check("transition_ok", (position, step, result))
        return result


RULES = Giveaway()
new_contract("game_result", lambda x: x is None or type(x) is int and x in (-1, 0, 1))


class Game:
    """Історія позицій містить початкову позицію і результат кожного кроку."""

    @contract(initial="position_ok", returns="None")
    def __init__(self, initial=Position()):
        check("required", initial.forced is None)
        self.positions = [initial]
        self.steps = []
        self.quiet = [0]
        self.validate()

    @contract(returns="None")
    def validate(self):
        check("required", len(self.positions) == len(self.steps) + 1 == len(self.quiet))
        check("position_ok", self.positions[-1])
        check("game_board", self.positions[-1].board)
        check("required", self.quiet[-1] >= 0)
        if self.steps:
            check("transition_ok", (self.positions[-2], self.steps[-1], self.positions[-1]))

    @property
    @contract(returns="position_ok")
    def position(self):
        return self.positions[-1]

    @contract(returns="game_result")
    def result(self):
        p = self.position
        if not RULES.legal(p):
            return p.side
        if p.forced is None and (self.positions.count(p) >= 3 or self.quiet[-1] >= 30):
            return DRAW
        return None

    @contract(returns="move_options")
    def moves(self):
        return RULES.legal(self.position) if self.result() is None else ()

    @contract(step="game_step", returns="position_ok")
    def play(self, step):
        self.validate()
        check("required", self.result() is None)
        before = self.position
        after = RULES.apply(before, step)
        calm = step.victim is None and abs(before.board[step.start]) == 2
        self.quiet.append(self.quiet[-1] + 1 if calm else 0)
        self.steps.append(step)
        self.positions.append(after)
        self.validate()
        check("required", self.position == after)
        return after

    @contract(returns="position_ok")
    def undo(self):
        """Скасувати весь хід, включно з незавершеною серією."""
        self.validate()
        check("required", bool(self.steps))
        size = len(self.steps)
        while self.steps:
            self.steps.pop()
            self.positions.pop()
            self.quiet.pop()
            if self.position.forced is None:
                break
        self.validate()
        check("required", len(self.steps) < size and self.position.forced is None)
        return self.position

    @contract(returns="list(str)")
    def history(self):
        turns = []
        for p, step in zip(self.positions, self.steps):
            if p.forced is None:
                turns.append(notation(step.start))
            turns[-1] += (":" if step.victim is not None else "–") + notation(step.end)
        check("required", len(turns) == sum(p.forced is None for p in self.positions[:-1]))
        return turns
