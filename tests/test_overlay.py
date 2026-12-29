import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from keep_or_sell.advisor import Action, Advice
from keep_or_sell.advisor.needs import Need
from keep_or_sell.ui.overlay import BG, FIR_COLOR, Overlay
from keep_or_sell.ui.theme import ACTION_COLORS


class OverlayLabels(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.overlay = Overlay.__new__(Overlay)
        self.overlay.window = Mock()
        self.overlay.canvas = tk.Canvas(self.root)
        self.overlay.fonts = {}

    def draw(self, scaling, screen, slot):
        self.root.tk.call("tk", "scaling", scaling)
        self.overlay.fonts = {}
        dets = [
            SimpleNamespace(x=100 + col * slot, y=100 + row * slot, w=slot, h=slot)
            for row, col in ((0, 0), (0, 1), (1, 0), (1, 1))
        ]
        advice = [
            Advice(
                "a",
                "a",
                "a",
                Action.KEEP,
                needs=[Need("A very long quest name", 1, True, "quest")],
            ),
            Advice(
                "b",
                "b",
                "b",
                Action.KEEP,
                needs=[Need("Long hideout station name", 1, False, "hideout")],
            ),
            Advice(
                "c", "c", "c", Action.TRADER, where="Very Long Trader Name", price=12345
            ),
            Advice("d", "d", "d", Action.FLEA, where="Flea", price=50000),
        ]
        self.overlay.show(*screen, dets, advice)
        canvas = self.overlay.canvas
        texts = [i for i in canvas.find_all() if canvas.type(i) == "text"]
        plates = [
            i
            for i in canvas.find_all()
            if canvas.type(i) == "rectangle" and canvas.itemcget(i, "fill") == BG
        ]
        self.assertEqual(len(texts), len(dets))
        self.assertEqual(len(plates), len(dets))
        for det, text, plate in zip(dets, texts, plates):
            x0, y0, x1, y1 = canvas.coords(plate)
            self.assertGreaterEqual(x0, det.x)
            self.assertGreaterEqual(y0, det.y)
            self.assertLessEqual(x1, det.x + det.w)
            self.assertLessEqual(y1, det.y + det.h)
            self.assertIn("\n", canvas.itemcget(text, "text"))
        return [
            (canvas.bbox(text), canvas.itemcget(text, "text"), canvas.coords(plate))
            for text, plate in zip(texts, plates)
        ]

    def test_labels_fit_adjacent_slots_at_100_and_225_percent_scaling(self):
        for screen, slot in (((1920, 1080), 63), ((3840, 2160), 126)):
            with self.subTest(screen=screen):
                normal = self.draw(96 / 72, screen, slot)
                enlarged = self.draw(216 / 72, screen, slot)
                self.assertEqual(normal, enlarged)
                self.assertTrue(normal[0][1].startswith("KEEP Quest\n"))
                self.assertTrue(normal[1][1].startswith("KEEP Hideout\n"))
                self.assertTrue(normal[0][1].endswith("..."))

    def test_small_items_do_not_draw_outside_their_bounds(self):
        self.assertIsNone(self.overlay._label("KEEP Quest", "Quest", 8, 8, 9))
        fitted = self.overlay._label("KEEP Quest", "Quest", 63, 20, 9)
        self.assertIsNotNone(fitted)
        self.assertNotIn("\n", fitted[1])

    def test_only_items_kept_for_fir_use_red(self):
        dets = [SimpleNamespace(x=100 + i * 70, y=100, w=63, h=63) for i in range(5)]
        advice = [
            Advice("a", "a", "a", Action.KEEP, fir=None, requires_fir=True),
            Advice("b", "b", "b", Action.TRADER, fir=True),
            Advice("c", "c", "c", Action.KEEP, fir=True),
            Advice("d", "d", "d", Action.FLEA, fir=True),
            Advice("e", "e", "e", Action.FLEA, requires_fir=True),
        ]
        self.overlay.show(1920, 1080, dets, advice)
        canvas = self.overlay.canvas
        outlines = [
            canvas.itemcget(item, "outline")
            for item in canvas.find_all()
            if canvas.type(item) == "rectangle" and canvas.itemcget(item, "outline")
        ]
        self.assertEqual(
            outlines,
            [
                FIR_COLOR,
                ACTION_COLORS[Action.TRADER],
                ACTION_COLORS[Action.KEEP],
                ACTION_COLORS[Action.FLEA],
                ACTION_COLORS[Action.FLEA],
            ],
        )
        text_colors = [
            canvas.itemcget(item, "fill")
            for item in canvas.find_all()
            if canvas.type(item) == "text"
        ]
        self.assertEqual(
            text_colors,
            [FIR_COLOR] + [ACTION_COLORS[a.action] for a in advice[1:]],
        )


if __name__ == "__main__":
    unittest.main()
