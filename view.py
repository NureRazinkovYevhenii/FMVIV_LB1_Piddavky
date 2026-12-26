"""Малювання поля й елементів керування у подвійному масштабі."""

import math
import os
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from game import BLACK, DRAW, WHITE, notation

W, H = 1140, 826
X, Y, CELL = 64, 130, 80
BG, PANEL, BORDER = "#101d23", "#192a31", "#304249"
INK, SOFT, MUTED = "#f5f5ed", "#b7c7c7", "#91a8aa"
GOLD, MINT, DEEP = "#ffca75", "#93e0bc", "#172428"
S = 2


def coords(rect):
    return tuple(round(n * S) for n in rect)


@lru_cache(None)
def font(size, bold=False):
    folder = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for file in [
        folder / ("segoeuib.ttf" if bold else "segoeui.ttf"),
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if bold else "") + ".ttf",
    ]:
        try:
            return ImageFont.truetype(str(file), size * S)
        except OSError:
            continue
    return ImageFont.load_default(size * S)


def crown(d, x, y, size, color):
    points = [
        (-0.47, -0.24),
        (-0.22, -0.06),
        (0, -0.4),
        (0.22, -0.06),
        (0.47, -0.24),
        (0.34, 0.2),
        (-0.34, 0.2),
    ]
    d.polygon([coords((x + a * size, y + b * size)) for a, b in points], fill=color)
    d.rounded_rectangle(
        coords((x - 0.34 * size, y + 0.27 * size, x + 0.34 * size, y + 0.37 * size)), 2, color
    )
    for a, b in [(-0.47, -0.24), (0, -0.4), (0.47, -0.24)]:
        px, py = x + a * size, y + b * size
        r = size * 0.065
        d.ellipse(coords((px - r, py - r, px + r, py + r)), fill=color)


@lru_cache(None)
def piece(value, size):
    """Шашка з тінню, рельєфним кантом і заглибленим центром."""
    img = Image.new("RGBA", coords((80, 80)))
    d = ImageDraw.Draw(img)
    d.ellipse(coords((6, 11, 74, 78)), fill=(0, 9, 13, 140))
    img = img.filter(ImageFilter.GaussianBlur(5))
    d = ImageDraw.Draw(img)
    light = value > 0

    def disk(radius, center_y, top, bottom):
        r, cy = radius * S, center_y * S
        mask = Image.new("L", (2 * r, 2 * r))
        ImageDraw.Draw(mask).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
        gradient = Image.linear_gradient("L").resize(mask.size)
        paint = ImageOps.colorize(gradient, top, bottom)
        img.paste(paint, (40 * S - r, cy - r), mask)

    if light:
        palette = [
            ("#886d51", "#82684f"),
            ("#fffbeb", "#b89f79"),
            ("#fffef3", "#e4ceb0"),
            ("#beaa8b", "#fff8df"),
            ("#fffaeb", "#eee1ca"),
            ("#cbb597", "#fffcef"),
            ("#ebdabc", "#fff8e8"),
        ]
    else:
        palette = [
            ("#131c25", "#060e16"),
            ("#74818b", "#0a111c"),
            ("#3d4c59", "#15212f"),
            ("#101924", "#5d6870"),
            ("#354455", "#16212d"),
            ("#121d26", "#55606e"),
            ("#192632", "#293745"),
        ]
    for (r, cy), colors in zip(
        [(33, 42), (33, 40), (32, 37), (29, 37), (28, 37), (22, 37), (21, 37)], palette
    ):
        disk(r, cy, *colors)
    if abs(value) == 2:
        crown(d, 40, 37, 32, "#8b5b22" if light else GOLD)
    return img.resize(coords((size, size)), Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def background():
    img = Image.new("RGB", coords((W, H)), BG)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(coords((32, 98, 736, 802)), 46, fill="#20333a", outline="#384b50", width=2)
    d.line(coords((32, 84, 1108, 84)), fill="#283b41", width=2)

    def label(x, y, t, size, bold=False, color=INK, align="lm"):
        d.text(coords((x, y)), t, font=font(size, bold), fill=color, anchor=align)

    for cy, color in [(52, "#b57f39"), (47, "#edab50"), (42, GOLD)]:
        d.ellipse(coords((34, cy - 13, 78, cy + 12)), fill=color, outline=BG, width=3)
    crown(d, 56, 41, 20, DEEP)
    label(92, 42, "Піддавки", 29, True)
    for rect in [(760, 98, 1108, 319), (760, 337, 1108, 720)]:
        d.rounded_rectangle(coords(rect), 38, fill=PANEL, outline=BORDER, width=2)
    board = Image.new("RGB", coords((640, 640)))
    for row in range(8):
        for col in range(8):
            dark = (row + col) % 2
            gradient = Image.linear_gradient("L").resize(coords((CELL, CELL)))
            colors = ("#548579", "#4b7c71") if dark else ("#efe5cd", "#e9ddc4")
            board.paste(ImageOps.colorize(gradient, *colors), coords((col * CELL, row * CELL)))
    mask = Image.new("L", board.size)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, board.width - 1, board.height - 1), radius=17, fill=255
    )
    img.paste(board, coords((X, Y)), mask)
    return img


class Painter:
    def __init__(self, ui):
        self.ui = ui
        self.img = background().copy()
        self.d = ImageDraw.Draw(self.img)
        self.buttons = {}

    def text(self, x, y, t, size=16, color=INK, bold=False, align="lm"):
        self.d.text(coords((x, y)), str(t), font=font(size, bold), fill=color, anchor=align)

    def box(self, rect, fill, r=12, border=None, width=1):
        if fill or border:
            self.d.rounded_rectangle(
                coords(rect), r * S, fill=fill, outline=border, width=width * S
            )

    def line(self, pts, color=BORDER, width=1):
        self.d.line(coords(pts), fill=color, width=width * S, joint="curve")

    def circle(self, x, y, r, color, border=None, width=1):
        self.d.ellipse(
            coords((x - r, y - r, x + r, y + r)), fill=color, outline=border, width=width * S
        )

    def token(self, x, y, v, size=76):
        sprite = piece(v, size)
        self.img.paste(sprite, coords((x - size / 2, y - size / 2)), sprite)

    def icon(self, name, x, y, c):
        def line(*pts):
            self.line([n + (x if i % 2 == 0 else y) for i, n in enumerate(pts)], c, 2)

        def arc(r, a, b):
            self.d.arc(coords((x - r, y - r, x + r, y + r)), a, b, fill=c, width=4)

        if name == "plus":
            line(-8, 0, 8, 0)
            line(0, -8, 0, 8)
        elif name == "close":
            line(-6, -6, 6, 6)
            line(-6, 6, 6, -6)
        elif name == "undo":
            line(-4, -8, -10, -2, -4, 4)
            line(-10, -2, 2, -2, 6, -1, 8, 2, 8, 5, 6, 8, 1, 8)
        elif name == "flip":
            arc(9, 185, 341)
            arc(9, 5, 161)
            line(3, -4, 9, -2, 9, -9)
            line(-3, 4, -9, 2, -9, 9)
        elif name == "hint":
            self.circle(x, y - 3, 7, None, c, 2)
            line(-4, 4, -3, 7, 3, 7, 4, 4)
            line(-2, 10, 2, 10)
        elif name == "clock":
            arc(9, 0, 360)
            line(0, -5, 0, 0, 5, 3)
        elif name == "book":
            line(-10, -7, -5, -8, 0, -6, 5, -8, 10, -7, 10, 8, 5, 7, 0, 9, -5, 7, -10, 8, -10, -7)
            line(0, -6, 0, 9)
        elif name == "people":
            self.circle(x - 3, y - 4, 4, None, c, 2)
            line(-10, 8, -10, 6, -8, 3, -4, 2, -1, 2, 3, 4, 4, 8)
            line(4, -8, 7, -6, 7, -3, 5, -1)
            line(6, 2, 10, 5, 10, 8)
        elif name == "bot":
            self.box((x - 10, y - 6, x + 10, y + 8), None, 4, c, 2)
            line(0, -10, 0, -6)
            for dx in (-4, 4):
                self.circle(x + dx, y + 1, 1.5, c)
        elif name in ("up", "down"):
            dy = 3 if name == "up" else -3
            line(-5, dy, 0, -dy, 5, dy)

    def button(self, name, rect, title="", ico="", kind="", enabled=True, size=16):
        x, y, r, b = rect
        hover = self.ui.hover == name and enabled
        bg = "#354a50" if hover else "#23363e"
        fg = INK if enabled else "#829499"
        edge = "#4b646a" if hover else "#354a51"
        if kind == "gold":
            bg, fg, edge = ("#ffdb9e" if hover else GOLD), DEEP, None
        if kind == "active":
            bg, fg, edge = "#27413e", MINT, MINT
        if kind == "flat":
            bg, fg, edge = ("#2c4046" if hover else None), (INK if hover else SOFT), None
        if enabled:
            self.buttons[name] = rect
        self.box(rect, bg, 12, edge)
        mid, cy = (x + r) / 2, (y + b) / 2
        length = font(size, True).getlength(title) / S if title else 0
        if ico:
            self.icon(ico, mid - (length / 2 + 5 if title else 0), cy, fg)
        if title:
            self.text(mid + (15 if ico else 0), cy - 1, title, size, fg, True, "mm")

    def board(self):
        u = self.ui
        for i in range(8):
            f = 7 - i if u.flipped else i
            for y in (114, 785):
                self.text(X + 40 + CELL * i, y, "abcdefgh"[f], 15, SOFT, True, "mm")
            for x in (48, 720):
                self.text(x, Y + 40 + CELL * i, 8 - f, 15, SOFT, True, "mm")
        game = u.game
        p = game.position
        opts = u.legal
        forced = opts and opts[0].victim is not None
        last = game.steps[-1] if game.steps else None
        for i in range(64):
            x, y = u.center(i)
            selected = i == u.selected
            movable = any(m.start == i for m in opts)
            target = next((m for m in opts if m.start == u.selected and m.end == i), None)
            if last and i in (last.start, last.end):
                self.box((x - 38, y - 38, x + 38, y + 38), "#899963", 5)
            if selected:
                self.box((x - 38, y - 38, x + 38, y + 38), "#c49e50", 6, GOLD, 3)
            elif u.hover == i and (movable or target):
                self.box((x - 38, y - 38, x + 38, y + 38), "#689d8c", 5, MINT, 2)
            if target:
                if target.victim is not None:
                    self.circle(x, y, 28, None, GOLD, 3)
                self.circle(x, y, 12, "#385a4c")
                self.circle(x, y, 9, GOLD)
            if i in p.blocked:
                self.line((x - 7, y - 7, x + 7, y + 7), "#b6c5ad", 2)
                self.line((x - 7, y + 7, x + 7, y - 7), "#b6c5ad", 2)
            if p.board[i]:
                if movable and forced and not selected:
                    self.circle(x, y, 36, None, GOLD, 3)
                self.token(x, y, p.board[i])
            if u.suggest and u.suggest.end == i:
                self.circle(x, y, 21, None, "#fff7ce", 2)

    def sidebar(self):
        u = self.ui
        g, p = u.game, u.game.position
        bot = u.bot
        self.button(
            "mode",
            (248, 22, 465, 66),
            "З комп’ютером" if bot else "Двоє гравців",
            "bot" if bot else "people",
            "flat",
            size=15,
        )
        self.icon("down", 450, 44, SOFT)
        self.button("rules", (780, 21, 925, 67), "Правила", "book", "flat")
        self.button("new", (942, 21, 1108, 67), "Нова гра", "plus", "gold")
        turn = "Хід білих" if p.side == WHITE else "Хід чорних"
        detail = "Оберіть шашку для ходу"
        if u.selected is not None:
            detail = "Оберіть підсвічене поле"
        if u.legal and u.legal[0].victim is not None:
            detail = "Взяття обов’язкове"
        if p.forced is not None:
            detail = "Продовжте серію взяттів"
        if u.suggest:
            detail = "Підказка   " + notation(u.suggest.start) + " → " + notation(u.suggest.end)
        if u.computer_turn():
            detail = "Комп’ютер обирає хід…"
        if u.notice:
            detail = u.notice
        if u.result is not None:
            turn = {WHITE: "Білі виграли", BLACK: "Чорні виграли", DRAW: "Нічия"}[u.result]
            detail = "Партію завершено"
        self.circle(792, 136, 8, "#2b5147")
        self.circle(792, 136, 4, MINT)
        self.text(812, 134, turn, 25, INK, True)
        self.text(784, 176, detail, 16, GOLD if u.notice or u.suggest else SOFT)
        self.line((784, 204, 1084, 204))
        self.line((933, 226, 933, 292))
        for side, x, name in [(WHITE, 786, "Білі"), (BLACK, 952, "Чорні")]:
            self.token(x + 22, 260, side, 50)
            title = name if not bot else ("Бот" if bot == side else "Ви")
            self.text(x + 57, 242, title, 15, SOFT, True)
            self.text(x + 57, 273, sum(v * side > 0 for v in p.board), 26, INK, True)
        self.icon("clock", 795, 373, MINT)
        self.text(817, 372, "Історія ходів", 19, INK, True)
        self.line((784, 406, 1084, 406))
        history = g.history()
        if history:
            rows = (len(history) + 1) // 2
            self.text(1080, 373, str(len(history)), 16, SOFT, False, "rm")
            for x, t in [(798, "№"), (851, "Білі"), (978, "Чорні")]:
                self.text(x, 432, t, 14, MUTED, True)
            end = rows - u.scroll
            for j, n in enumerate(range(max(0, end - 6), end)):
                y = 470 + 36 * j
                if n == rows - 1:
                    self.box((780, y - 16, 1087, y + 17), "#27413e", 7)
                self.text(798, y, n + 1, 15, MUTED)
                for column in (0, 1):
                    k = n * 2 + column
                    if k < len(history):
                        t = history[k]
                        sx = 849 + column * 124
                        self.text(
                            sx,
                            y,
                            t if len(t) <= 11 else t[:5] + "…" + t[-5:],
                            15 if len(t) < 10 else 13,
                            MINT if k == len(history) - 1 else INK,
                            True,
                        )
            if rows > 6:
                self.button("older", (994, 673, 1035, 708), ico="up", kind="flat", enabled=end > 6)
                self.button(
                    "later", (1042, 673, 1083, 708), ico="down", kind="flat", enabled=u.scroll > 0
                )
                self.text(793, 690, f"{end - 5}–{end} з {rows}", 14, MUTED)
        else:
            for dx, dy in [(-31, 12), (21, -23)]:
                self.circle(934 + dx, 531 + dy, 21, "#22363e", "#567077", 2)
                self.circle(934 + dx, 531 + dy, 15, None, "#567077", 1)
            for i in range(8):
                a = math.radians(182 + i * 12)
                self.circle(929 + math.cos(a) * 35, 531 + math.sin(a) * 35, 1.6, MINT)
            self.line((913, 490, 922, 496, 913, 503), MINT, 2)
            self.text(934, 593, "Перший хід за білими", 17, INK, True, "mm")
            self.text(934, 624, "Тут з’являться записи ходів", 15, MUTED, False, "mm")
        self.button("undo", (760, 740, 896, 802), "Назад", "undo", enabled=u.can_undo())
        self.button(
            "hint",
            (907, 740, 1037, 802),
            "Підказка",
            "hint",
            enabled=bool(u.legal) and not u.computer_turn(),
            size=15,
        )
        self.button("flip", (1048, 740, 1108, 802), ico="flip")

    def dialog(self):
        u = self.ui
        mode = u.dialog
        self.buttons.clear()
        self.img = Image.blend(self.img, Image.new("RGB", self.img.size, "#020b10"), 0.69)
        self.d = ImageDraw.Draw(self.img)
        h = {"new": 418, "rules": 560, "end": 310}[mode]
        top = (H - h) // 2
        self.box((304, top, 836, top + h), PANEL, 24, "#42585c")
        self.button("close", (767, top + 19, 815, top + 63), ico="close", kind="flat")
        if mode == "new":
            self.text(340, top + 46, "Нова гра", 25, INK, True)
            self.text(340, top + 102, "Режим гри", 16, SOFT)
            for x, key, t, ico in [
                (340, "local", "Удвох", "people"),
                (576, "cpu", "З комп’ютером", "bot"),
            ]:
                self.button(
                    key,
                    (x, top + 129, x + 224, top + 187),
                    t,
                    ico,
                    "active" if bool(u.pending) == (key == "cpu") else "",
                )
            if u.pending:
                self.text(340, top + 226, "Ваш колір", 16, SOFT)
                for x, key, t, side in [
                    (340, "white", "Білі", WHITE),
                    (576, "black", "Чорні", BLACK),
                ]:
                    self.button(
                        key,
                        (x, top + 251, x + 224, top + 305),
                        t,
                        kind="active" if u.pending == -side else "",
                    )
                    self.token(x + 43, top + 278, side, 33)
            else:
                self.text(340, top + 239, "Грайте по черзі на одному пристрої.", 17)
                self.text(340, top + 270, "Білі ходять першими.", 16, SOFT)
            self.button(
                "start", (340, top + 337, 800, top + 390), "Почати гру", kind="gold", size=17
            )
        elif mode == "rules":
            self.text(340, top + 46, "Як грати", 25, INK, True)
            for j, (title, lines) in enumerate(
                [
                    (
                        "Мета гри",
                        (
                            "Позбудьтеся всіх своїх шашок або залиштеся",
                            "без можливих ходів. Так ви переможете.",
                        ),
                    ),
                    (
                        "Хід і взяття",
                        (
                            "Шашка ходить уперед по діагоналі, б’є в обидва",
                            "боки. Якщо є взяття, його треба виконати.",
                        ),
                    ),
                    (
                        "Серія та дамка",
                        (
                            "Продовжуйте бити тією самою шашкою. На останній",
                            "горизонталі вона стає дамкою і може одразу бити",
                            "на будь-яку відстань по діагоналі.",
                        ),
                    ),
                    (
                        "Нічия",
                        ("Три повторення позиції або 30 ходів поспіль", "лише дамками без взяття."),
                    ),
                ]
            ):
                y = top + 102 + 94 * j + (22 if j == 3 else 0)
                self.text(340, y, title, 17, GOLD, True)
                for i, line in enumerate(lines):
                    self.text(340, y + 26 + i * 22, line, 16, INK)
            self.button("ok", (340, top + 486, 800, top + 536), "Зрозуміло", kind="gold")
        else:
            crown(self.d, 570, top + 63, 58, GOLD)
            self.text(
                570,
                top + 128,
                {WHITE: "Перемога білих!", BLACK: "Перемога чорних!", DRAW: "Нічия"}[u.result],
                28,
                INK,
                True,
                "mm",
            )
            if u.result == DRAW:
                reason = (
                    "Потрійне повторення позиції"
                    if u.game.positions.count(u.game.position) >= 3
                    else "30 ходів дамками без взяття"
                )
            else:
                reason = (
                    "Не залишилося шашок"
                    if not any(v * u.result > 0 for v in u.game.position.board)
                    else "Немає дозволених ходів"
                )
            self.text(570, top + 171, reason, 17, SOFT, False, "mm")
            self.button("closegame", (340, top + 222, 560, top + 278), "До дошки")
            self.button("rematch", (575, top + 222, 800, top + 278), "Зіграти ще", kind="gold")

    def render(self):
        self.board()
        self.sidebar()
        if self.ui.dialog:
            self.dialog()
        return self.img, self.buttons
