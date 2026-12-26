"""Піддавки. Запуск: python main.py"""

import sys
import tkinter as tk

from PIL import Image, ImageTk

from bot import choose
from game import BLACK, WHITE, Game
from view import BG, CELL, H, Painter, W, X, Y, piece


class Session:
    """Стан взаємодії з дошкою. Правила й перевірки містяться в game.py."""

    def __init__(self):
        self.bot = self.pending = 0
        self.new_game()

    def new_game(self):
        self.game = Game()
        self.bot = self.pending
        self.flipped = self.bot == WHITE
        self.dialog = None
        self.sync()

    def sync(self):
        self.result = self.game.result()
        self.legal = self.game.moves()
        self.selected = self.game.position.forced
        self.hover = self.suggest = None
        self.notice = ""
        self.scroll = 0
        if self.result is not None:
            self.dialog = "end"

    def computer_turn(self):
        return self.result is None and self.game.position.side == self.bot

    def can_undo(self):
        if not self.bot:
            return bool(self.game.steps)
        return any(p.side != self.bot for p in self.game.positions[:-1])

    def center(self, square):
        i = 63 - square if self.flipped else square
        return X + CELL * (i % 8 + 0.5), Y + CELL * (i // 8 + 0.5)

    def board_click(self, i):
        if self.result is not None or self.computer_turn() or self.dialog:
            return
        self.notice = ""
        self.suggest = None
        p = self.game.position
        for move in self.legal:
            if move.start == self.selected and move.end == i:
                self.game.play(move)
                self.sync()
                return
        if self.selected == i and p.forced is None:
            self.selected = None
        elif any(m.start == i for m in self.legal):
            self.selected = i
        elif p.forced is not None:
            self.notice = "Бийте тією самою шашкою"
        elif self.legal[0].victim is not None:
            self.notice = "Потрібно взяти шашку"
        elif p.board[i] * p.side < 0:
            self.notice = "Це шашка суперника"
        elif self.selected is not None:
            self.notice = "Сюди ходити не можна"
        elif p.board[i]:
            self.notice = "Ця шашка не має ходу"

    def action(self, name):
        if name in ("mode", "new"):
            self.pending = self.bot
            self.dialog = "new"
        elif name in ("close", "ok", "closegame"):
            self.dialog = None
        elif name == "rules":
            self.dialog = "rules"
        elif name == "local":
            self.pending = 0
        elif name in ("cpu", "white"):
            self.pending = BLACK
        elif name == "black":
            self.pending = WHITE
        elif name in ("rematch", "start"):
            if name == "rematch":
                self.pending = self.bot
            self.new_game()
        elif name == "flip":
            self.flipped = not self.flipped
        elif name == "undo" and self.can_undo():
            self.game.undo()
            while self.bot and self.game.position.side == self.bot and self.game.steps:
                self.game.undo()
            self.sync()
        elif name == "hint" and self.legal and not self.computer_turn():
            self.notice = ""
            self.suggest = choose(self.game.position)
            self.selected = self.suggest.start
        elif name in ("older", "later"):
            limit = max(0, (len(self.game.history()) + 1) // 2 - 6)
            self.scroll = max(0, min(limit, self.scroll + (1 if name == "older" else -1)))


class Window:
    def __init__(self, root):
        self.root = root
        self.ui = Session()
        self.task = self.repaint = None
        self.buttons = {}
        self.scale = 1
        self.dx = self.dy = 0
        self.root.title("Піддавки")
        self.root.configure(bg=BG)
        self.icon = ImageTk.PhotoImage(piece(2, 32))
        self.root.iconphoto(True, self.icon)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        self.fit(min(1.3, (sw - 64) / W, (sh - 116) / H))
        root.minsize(min(740, sw - 40), min(536, sh - 100))
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.frame = self.canvas.create_image(0, 0, anchor="nw")
        self.canvas.bind("<Configure>", self.resize)
        self.canvas.bind("<Motion>", self.motion)
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<MouseWheel>", self.wheel)
        self.canvas.bind("<Button-4>", lambda e: self.wheel(e, 1))
        self.canvas.bind("<Button-5>", lambda e: self.wheel(e, -1))
        root.bind("<Escape>", self.escape)
        root.bind("<Control-z>", lambda e: self.shortcut("undo"))
        root.bind("<Control-n>", lambda e: self.shortcut("new"))
        root.bind("<F1>", lambda e: self.shortcut("rules"))
        root.bind(
            "<F11>", lambda e: root.attributes("-fullscreen", not root.attributes("-fullscreen"))
        )

    def fit(self, s):
        self.root.geometry(f"{int(W * s)}x{int(H * s)}")

    def resize(self, event):
        if self.repaint is not None:
            self.root.after_cancel(self.repaint)
        self.repaint = self.root.after(45, self.draw)

    def draw(self):
        self.repaint = None
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        if min(w, h) < 2:
            return
        self.scale = min(w / W, h / H)
        size = (round(W * self.scale), round(H * self.scale))
        self.dx, self.dy = (w - size[0]) // 2, (h - size[1]) // 2
        image, self.buttons = Painter(self.ui).render()
        self.photo = ImageTk.PhotoImage(image.resize(size, Image.Resampling.LANCZOS))
        self.canvas.coords(self.frame, self.dx, self.dy)
        self.canvas.itemconfigure(self.frame, image=self.photo)

    def refresh(self):
        if self.task is not None:
            self.root.after_cancel(self.task)
            self.task = None
        self.draw()
        if not self.ui.dialog and self.ui.computer_turn():
            self.task = self.root.after(480, self.bot_move)

    def bot_move(self):
        self.task = None
        if self.ui.dialog or not self.ui.computer_turn():
            return
        self.ui.game.play(choose(self.ui.game.position))
        self.ui.sync()
        self.refresh()

    def locate(self, event):
        x, y = (event.x - self.dx) / self.scale, (event.y - self.dy) / self.scale
        for name, (x1, y1, x2, y2) in self.buttons.items():
            if x1 <= x < x2 and y1 <= y < y2:
                return name
        if not self.ui.dialog and X <= x < X + CELL * 8 and Y <= y < Y + CELL * 8:
            i = int((y - Y) // CELL) * 8 + int((x - X) // CELL)
            return 63 - i if self.ui.flipped else i
        return None

    def motion(self, event):
        item = self.locate(event)
        if isinstance(item, int) and (
            self.ui.computer_turn()
            or not any(
                m.start == item or (m.start == self.ui.selected and m.end == item)
                for m in self.ui.legal
            )
        ):
            item = None
        if item != self.ui.hover:
            self.ui.hover = item
            self.canvas.configure(cursor="hand2" if item is not None else "")
            if self.repaint is None:
                self.repaint = self.root.after(10, self.draw)

    def click(self, event):
        item = self.locate(event)
        if isinstance(item, int):
            self.ui.board_click(item)
        elif item is not None:
            self.ui.action(item)
            self.ui.hover = None
        else:
            return
        self.refresh()

    def wheel(self, event, direction=None):
        if not self.ui.dialog and (event.x - self.dx) / self.scale >= 760:
            self.ui.action("older" if (direction or event.delta) > 0 else "later")
            self.draw()

    def shortcut(self, key):
        if not self.ui.dialog:
            self.ui.action(key)
            self.refresh()

    def escape(self, event):
        if self.ui.dialog:
            self.ui.dialog = None
        elif self.root.attributes("-fullscreen"):
            self.root.attributes("-fullscreen", False)
        else:
            self.ui.selected = self.ui.game.position.forced
            self.ui.suggest = None
            self.ui.notice = ""
        self.refresh()


def main():
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.SetProcessDPIAware()
    if "--self-test" in sys.argv:
        from test_ui import check_window

        check_window()
        return
    root = tk.Tk()
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
