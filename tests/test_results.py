import tkinter as tk
import unittest

from keep_or_sell.advisor import Action, Advice
from keep_or_sell.advisor.needs import Need
from keep_or_sell.ui.results import Results


class ResultsSorting(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.results = Results(self.root)
        zebra = Advice(
            "z",
            "Zebra",
            "z",
            Action.TRADER,
            where="Mechanic",
            price=12000,
            per_slot=3000,
        )
        alpha = Advice(
            "a", "alpha", "a", Action.FLEA, where="Flea", price=900, per_slot=900
        )
        beta = Advice(
            "b",
            "Beta",
            "b",
            Action.KEEP,
            price=10000,
            per_slot=5000,
            needs=[Need("Medstation", 3, False, "hideout")],
        )
        delta = Advice(
            "d", "delta", "d", Action.TRADER, where="Therapist", price=50, per_slot=50
        )
        self.advice = [zebra, alpha, beta, delta, alpha, delta, delta]
        self.results.show(self.advice)

    def click(self, column):
        command = self.results.table.heading(column, "command")
        self.root.tk.call(command)

    def names(self):
        table = self.results.table
        return [table.item(row, "text") for row in table.get_children()]

    def values(self, column):
        table = self.results.table
        return [table.set(row, column) for row in table.get_children()]

    def test_default_sort_uses_action_priority_then_name(self):
        extra = [
            Advice("k1", "aardvark", "k1", Action.KEEP, price=1),
            Advice("k2", "Zulu", "k2", Action.KEEP, price=50000),
            Advice("n", "No buyer", "n", Action.NONE),
            Advice("m", "Money", "m", Action.MONEY),
        ]
        self.results.show(list(reversed(self.advice + extra)))
        self.assertEqual(
            self.names(),
            [
                "aardvark",
                "Beta",
                "Zulu",
                "alpha",
                "delta",
                "Zebra",
                "No buyer",
                "Money",
            ],
        )

    def test_fir_column_shows_requirement_not_detected_status(self):
        copies = [
            Advice("x", "Item", "x", Action.KEEP, fir=True, requires_fir=True),
            Advice("x", "Item", "x", Action.KEEP, fir=None, requires_fir=True),
            Advice("x", "Item", "x", Action.KEEP, fir=True),
            Advice("x", "Item", "x", Action.FLEA, fir=True),
            Advice("x", "Item", "x", Action.TRADER, fir=True),
        ]
        self.results.show(copies)
        table = self.results.table
        rows = list(table.get_children())
        self.assertEqual(self.values("fir"), ["Yes", "No", "No", "No"])
        self.assertEqual(table.set(rows[0], "qty"), "2")
        for row in rows:
            self.assertEqual(table.item(row, "text"), "Item")
        self.click("fir")
        self.assertEqual(self.values("fir"), ["No", "No", "No", "Yes"])
        self.results.show(list(reversed(copies)))
        self.assertEqual(self.values("fir"), ["No", "No", "No", "Yes"])

    def test_item_heading_sorts_case_insensitively_and_reverses(self):
        self.assertEqual(self.names(), ["Beta", "alpha", "delta", "Zebra"])
        self.click("#0")
        self.assertEqual(self.names(), ["alpha", "Beta", "delta", "Zebra"])
        self.assertEqual(self.results.table.heading("#0", "text"), "Item ↑")
        self.click("#0")
        self.assertEqual(self.names(), ["Zebra", "delta", "Beta", "alpha"])
        self.assertEqual(self.results.table.heading("#0", "text"), "Item ↓")

    def test_numeric_columns_sort_by_value_not_formatted_text(self):
        for column, expected in (
            ("qty", ["1", "1", "2", "3"]),
            ("each", ["50", "900", "10 000", "12 000"]),
            ("total", ["150", "1 800", "10 000", "12 000"]),
            ("slot", ["50", "900", "3 000", "5 000"]),
        ):
            with self.subTest(column=column):
                self.click(column)
                self.assertEqual(self.values(column), expected)
                self.click(column)
                self.assertEqual(self.values(column), list(reversed(expected)))

    def test_text_columns_sort_and_reset_direction_on_column_change(self):
        self.click("where")
        self.assertEqual(self.values("where"), ["", "Flea", "Mechanic", "Therapist"])
        self.click("where")
        self.click("action")
        self.assertEqual(self.values("action"), ["Flea", "Keep", "Trader", "Trader"])
        self.assertEqual(self.results.table.heading("where", "text"), "Sell to")
        self.assertEqual(self.results.table.heading("action", "text"), "Do ↑")
        self.click("needs")
        self.assertEqual(self.values("needs"), ["", "", "", "3x Medstation"])

    def test_sort_is_preserved_when_results_refresh(self):
        self.click("each")
        self.click("each")
        self.results.show(list(reversed(self.advice)))
        self.assertEqual(self.values("each"), ["12 000", "10 000", "900", "50"])
        self.assertEqual(self.results.table.heading("each", "text"), "₽ each ↓")


if __name__ == "__main__":
    unittest.main()
