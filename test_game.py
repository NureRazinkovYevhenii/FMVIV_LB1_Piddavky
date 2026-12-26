"""Запуск: python -m unittest -v"""

import random
import unittest
from dataclasses import FrozenInstanceError

from contracts import ContractNotRespected, all_disabled, check

from bot import choose
from game import BLACK, DRAW, START, WHITE, Game, Position, Step, notation


def pos(pieces, side=WHITE):
    board = [0] * 64
    for i, value in pieces.items():
        board[i] = value
    return Position(tuple(board), side)


class Contracts(unittest.TestCase):
    def test_enabled(self):
        self.assertFalse(all_disabled())
        for value in (-1, 0, 64, True, "b6"):
            with self.assertRaises(ContractNotRespected):
                notation(value)

    def test_invalid_board(self):
        for bad in [(), START[1:], (3,) + START[1:], (0,) * 63 + (1,)]:
            with self.assertRaises(ContractNotRespected):
                Position(bad)
        for board in ({1: 1}, {62: -1}, {26: 3}, {32: 1, 31: -7}):
            with self.assertRaises(ContractNotRespected):
                pos(board)
        with self.assertRaises(ContractNotRespected):
            pos({i: 1 for i in range(8, 56) if (i // 8 + i % 8) % 2})
        with self.assertRaises(ContractNotRespected):
            Position(START, 0)
        with self.assertRaises(ContractNotRespected):
            Position(START, WHITE, 40, (33,))

    def test_preconditions(self):
        g = Game()
        with self.assertRaises(ContractNotRespected):
            g.undo()
        with self.assertRaises(ContractNotRespected):
            g.play(Step(17, 24))
        with self.assertRaises(ContractNotRespected):
            g.play(Step(40, 26))
        with self.assertRaises(ContractNotRespected):
            g.play("a3-b4")
        self.assertEqual(g.position, Position())
        self.assertEqual(g.history(), [])

    def test_wrong_transition_rejected(self):
        p = Position()
        with self.assertRaises(ContractNotRespected):
            check("transition_ok", (p, Step(40, 33), p))
        with self.assertRaises(FrozenInstanceError):
            p.side = BLACK

    def test_illegal_shape(self):
        for coords in [(40, 42), (17, 17), (40, 26, 35), (40, 26, 26)]:
            with self.assertRaises(ContractNotRespected):
                Step(*coords)


class Gameplay(unittest.TestCase):
    def test_start_and_undo(self):
        g = Game()
        self.assertEqual(len(g.moves()), 7)
        self.assertEqual(START.count(WHITE), 12)
        self.assertEqual(START.count(BLACK), 12)
        g.play(Step(40, 33))
        self.assertEqual(g.history(), ["a3–b4"])
        self.assertEqual(g.position.side, BLACK)
        self.assertEqual(g.undo(), Position())

    def test_must_capture_backwards(self):
        g = Game(pos({26: 1, 35: -1, 46: 1}))
        self.assertEqual(g.moves(), (Step(26, 44, 35),))
        with self.assertRaises(ContractNotRespected):
            g.play(Step(46, 37))
        g.play(g.moves()[0])
        self.assertEqual(g.result(), BLACK)
        self.assertFalse(g.moves())
        with self.assertRaises(ContractNotRespected):
            g.play(Step(44, 37))

    def test_chain_and_undo(self):
        p = pos({40: 1, 33: -1, 19: -1, 46: 1, 37: -1})
        g = Game(p)
        g.play(Step(40, 26, 33))
        self.assertEqual(g.position.forced, 26)
        self.assertEqual(g.moves(), (Step(26, 12, 19),))
        with self.assertRaises(ContractNotRespected):
            g.play(Step(46, 28, 37))
        g.play(g.moves()[0])
        self.assertEqual(g.history(), ["a3:c5:e7"])
        self.assertEqual(g.undo(), p)
        g.play(Step(40, 26, 33))
        self.assertEqual(g.undo(), p)

    def test_promotion_mid_chain(self):
        g = Game(pos({17: 1, 10: -1, 21: -1}))
        g.play(Step(17, 3, 10))
        self.assertEqual(g.position.board[3], 2)
        self.assertEqual({m.end for m in g.moves()}, {30, 39})
        g.play(Step(3, 39, 21))
        self.assertEqual(g.result(), BLACK)

    def test_king_cannot_reverse_through_victim(self):
        g = Game(pos({35: 2, 26: -1, 44: -1}))
        self.assertEqual({m.end for m in g.moves()}, {17, 8, 53, 62})
        g.play(Step(35, 17, 26))
        self.assertEqual(g.position.side, BLACK)

    def test_king_slide_and_black_promotion(self):
        g = Game(pos({35: 2, 1: -1}))
        self.assertIn(Step(35, 7), g.moves())
        g = Game(pos({49: -1, 40: 1}, BLACK))
        g.play(Step(49, 58))
        self.assertEqual(g.position.board[58], -2)

    def test_blocked_wins(self):
        g = Game(pos({8: 1, 1: -1}))
        self.assertEqual(g.result(), WHITE)

    def test_repetition(self):
        g = Game(pos({56: 2, 1: -2}))
        for _ in range(2):
            for a, b in [(56, 49), (1, 10), (49, 56), (10, 1)]:
                g.play(Step(a, b))
        self.assertEqual(g.result(), DRAW)
        g.undo()
        self.assertIsNone(g.result())

    def test_bot_and_random_play(self):
        self.assertIn(choose(Position()), Game().moves())
        rng = random.Random(14)
        for _ in range(12):
            g = Game()
            for _ in range(160):
                if g.result() is not None:
                    self.assertEqual(g.moves(), ())
                    break
                old = g.position
                m = rng.choice(g.moves())
                new = g.play(m)
                count = lambda p: sum(bool(v) for v in p.board)
                self.assertEqual(count(old) - count(new), int(m.victim is not None))
                self.assertEqual(new.side == old.side, new.forced is not None)
            while g.steps:
                g.undo()
            self.assertEqual(g.position, Position())


if __name__ == "__main__":
    unittest.main(verbosity=2)
