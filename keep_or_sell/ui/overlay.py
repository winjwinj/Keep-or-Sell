"""The transparent, click-through window that labels items over the game.

It is a borderless topmost window covering the screen. One color is made
fully transparent, and the window passes all mouse input on to the game.
It only draws; it never reads from or writes to the game.
"""

import tkinter as tk
from tkinter import font as tkfont

from .. import vision
from ..advisor import Action, Advice, label
from ..vision import Detection
from ..win32 import click_through
from .theme import ACTION_COLORS, BG, FONT

TRANSPARENT = "#010203"  # a color nothing else uses: drawn as see-through
FIR_COLOR = "#ef4444"


def _truncate(text: str, font: tkfont.Font, width: int) -> str:
    if font.measure(text) <= width:
        return text
    suffix = "..."
    if font.measure(suffix) > width:
        return ""
    while text and font.measure(text + suffix) > width:
        text = text[:-1]
    return text.rstrip() + suffix


class Overlay:
    def __init__(self, root: tk.Tk):
        self.window = tk.Toplevel(root)
        self.window.overrideredirect(True)  # no title bar or border
        self.window.attributes("-topmost", True)
        self.window.configure(bg=TRANSPARENT)
        self.window.attributes("-transparentcolor", TRANSPARENT)
        self.canvas = tk.Canvas(self.window, bg=TRANSPARENT, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.window.withdraw()
        click_through(self.window)
        self.visible = False
        self.fonts: dict[int, tkfont.Font] = {}

    def _font(self, size: int) -> tkfont.Font:
        if size not in self.fonts:
            self.fonts[size] = tkfont.Font(
                root=self.canvas, family=FONT, size=-size, weight="bold"
            )
        return self.fonts[size]

    def _label(
        self, first: str, second: str, width: int, height: int, size: int
    ) -> tuple[tkfont.Font, str] | None:
        width -= 8
        height -= 5
        if width <= 0 or height <= 0:
            return None
        minimum = min(size, max(6, round(size * 0.6)))
        for pixels in range(size, minimum - 1, -1):
            font = self._font(pixels)
            lines = 2 if second else 1
            if (
                font.measure(first) <= width
                and font.metrics("linespace") * lines <= height
            ):
                break
        else:
            font = self._font(minimum)
        line_height = font.metrics("linespace")
        if line_height > height:
            return None
        first = _truncate(first, font, width)
        if not first:
            return None
        second = _truncate(second, font, width) if line_height * 2 <= height else ""
        return font, f"{first}\n{second}" if second else first

    def show(
        self, width: int, height: int, dets: list[Detection], advice: list[Advice]
    ):
        """Outline and label every item, over a screen of width x height."""
        c = self.canvas
        c.delete("all")
        self.window.geometry(f"{width}x{height}+0+0")
        size = max(9, round((7 * 96 / 72) * vision.scale_for(width, height)))
        for d, a in zip(dets, advice):
            if a.action == Action.MONEY:
                continue
            color = (
                FIR_COLOR
                if a.action == Action.KEEP and a.requires_fir
                else ACTION_COLORS[a.action]
            )
            c.create_rectangle(
                d.x + 1,
                d.y + 1,
                d.x + d.w - 1,
                d.y + d.h - 1,
                outline=color,
                width=2,
            )
            first, second = label(a)
            fitted = self._label(first, second, d.w, d.h, size)
            if fitted is None:
                continue
            font, text = fitted
            t = c.create_text(
                d.x + 4, d.y + d.h - 3, text=text, anchor="sw", fill=color, font=font
            )
            # a dark plate behind the text keeps it readable on any icon
            x0, y0, x1, y1 = c.bbox(t)
            plate = c.create_rectangle(
                x0 - 2, y0 - 1, x1 + 2, y1 + 1, fill=BG, outline=""
            )
            c.tag_lower(plate, t)
        self.window.deiconify()
        self.window.lift()
        self.visible = True

    def hide(self):
        self.window.withdraw()
        self.visible = False
