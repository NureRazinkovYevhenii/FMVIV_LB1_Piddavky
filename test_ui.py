"""Перевірки керування грою та окремий тест вікна Tk."""

import tkinter as tk
import unittest

from game import BLACK, WHITE, Game, Position, Step
from main import Session, Window
from view import Painter


class Controls(unittest.TestCase):
    def test_black_player_and_undo(self):
        u = Session()
        for name in ("new", "cpu", "black", "start"):
            u.action(name)
        self.assertTrue(u.computer_turn())
        self.assertTrue(u.flipped)
        u.game.play(Step(40, 33))
        u.sync()
        self.assertFalse(u.can_undo())
        u.board_click(17)
        u.board_click(26)
        self.assertTrue(u.can_undo())
        u.action("undo")
        self.assertEqual(u.game.history(), ["a3–b4"])
        self.assertEqual(u.game.position.side, BLACK)

    def test_bot_reply_undo(self):
        u = Session()
        u.action("cpu")
        u.action("start")
        u.board_click(42)
        u.board_click(35)
        self.assertTrue(u.computer_turn())
        u.game.play(u.legal[0])
        u.sync()
        u.action("undo")
        self.assertEqual(u.game.position, Position())

    def test_end_and_rematch(self):
        u = Session()
        board = [0] * 64
        board[26], board[35] = 1, -1
        u.game = Game(Position(tuple(board)))
        u.sync()
        u.board_click(26)
        u.board_click(44)
        self.assertEqual(u.result, BLACK)
        self.assertEqual(u.dialog, "end")
        _, buttons = Painter(u).render()
        self.assertIn("rematch", buttons)
        u.action("rematch")
        self.assertIsNone(u.dialog)
        self.assertEqual(u.game.position.side, WHITE)
        self.assertEqual(u.game.position, Position())


def check_window():
    """Справжнє вікно, події миші й таймер відповіді бота."""
    root = tk.Tk()
    root.attributes("-alpha", 0.0)
    errors = []
    root.report_callback_exception = lambda exc, val, tb: errors.append(val)
    try:
        app = Window(root)
        root.geometry("840x650")
        root.update()
        app.draw()

        def click(key):
            if isinstance(key, str):
                a, b, c, d = app.buttons[key]
                x, y = (a + c) / 2, (b + d) / 2
            else:
                x, y = app.ui.center(key)
            app.canvas.event_generate(
                "<Button-1>", x=round(app.dx + x * app.scale), y=round(app.dy + y * app.scale)
            )
            root.update()
            if errors:
                raise errors[0]

        for key in ("rules", "ok", "hint", "flip", 42, 35):
            if key == 42:
                app.escape(None)
            click(key)
        assert app.ui.game.history() == ["c3–d4"]
        for key in (17, 26, 35, 17, "undo"):
            click(key)
        assert app.ui.game.history() == ["c3–d4", "b6–c5"]
        for key in ("new", "cpu", "white", "start", 40, 33):
            click(key)
        root.after(1250, root.quit)
        root.mainloop()
        if errors:
            raise errors[0]
        assert len(app.ui.game.history()) == 2
        click("undo")
        assert not app.ui.game.steps
    finally:
        root.destroy()


if __name__ == "__main__":
    check_window()
    print("Tk OK")
