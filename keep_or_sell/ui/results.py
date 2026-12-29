"""The results table under the settings, and the totals line above it."""

import tkinter as tk
from tkinter import ttk

from ..advisor import Action, Advice, need_summary, rub
from .theme import ACTION_COLORS

# (column, heading, width); the item name is the tree column "#0"
COLUMNS = [
    ("qty", "Qty", 40),
    ("fir", "Needs FIR", 85),
    ("action", "Do", 60),
    ("where", "Sell to", 90),
    ("each", "₽ each", 75),
    ("total", "₽ total", 80),
    ("slot", "₽ / slot", 75),
    ("needs", "Needed for", 360),
]
NUMERIC = {"qty", "each", "total", "slot"}
ACTION_ORDER = [Action.KEEP, Action.FLEA, Action.TRADER, Action.NONE, Action.MONEY]


class Results:
    """One row per item, action and FIR requirement, with copies counted in Qty."""

    def __init__(self, root: tk.Misc):
        self.sort_column: str | None = None
        self.sort_descending = False
        self.totals = tk.StringVar()
        ttk.Label(
            root, textvariable=self.totals, style="Total.TLabel", padding=(12, 8)
        ).pack(fill="x")
        frame = ttk.Frame(root, padding=(12, 0, 12, 12))
        frame.pack(fill="both", expand=True)
        self.table = ttk.Treeview(
            frame, columns=[c for c, _, _ in COLUMNS], show="tree headings"
        )
        self.table.heading(
            "#0", text="Item", anchor="w", command=lambda: self._sort_by("#0")
        )
        self.table.column("#0", width=250)
        for col, heading, width in COLUMNS:
            anchor = "e" if col in NUMERIC else "w"
            self.table.heading(
                col, text=heading, anchor=anchor, command=lambda c=col: self._sort_by(c)
            )
            self.table.column(col, width=width, anchor=anchor, stretch=col == "needs")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        for action, color in ACTION_COLORS.items():
            self.table.tag_configure(action, foreground=color)

    def show(self, advice: list[Advice]):
        self._fill_table(advice)
        self._apply_sort()
        self._sum_up(advice)

    def _sort_by(self, column: str):
        self.sort_descending = (
            not self.sort_descending if self.sort_column == column else False
        )
        self.sort_column = column
        self._apply_sort()
        for col, heading in [("#0", "Item"), *((c, h) for c, h, _ in COLUMNS)]:
            indicator = (
                (" ↓" if self.sort_descending else " ↑") if col == column else ""
            )
            self.table.heading(col, text=heading + indicator)

    def _apply_sort(self):
        column = self.sort_column
        if column is None:
            return
        table = self.table

        def key(item):
            value = (
                table.item(item, "text") if column == "#0" else table.set(item, column)
            )
            return (
                int(value.replace(" ", "")) if column in NUMERIC else value.casefold()
            )

        for index, item in enumerate(
            sorted(table.get_children(), key=key, reverse=self.sort_descending)
        ):
            table.move(item, "", index)

    def _fill_table(self, advice: list[Advice]):
        """Group by action priority, then sort items by name."""
        t = self.table
        t.delete(*t.get_children())
        groups: dict[tuple, list[Advice]] = {}
        for a in advice:
            needs_fir = a.action == Action.KEEP and a.requires_fir
            groups.setdefault((a.item_id, a.action, needs_fir), []).append(a)
        rank = {action: i for i, action in enumerate(ACTION_ORDER)}
        for group in sorted(
            groups.values(), key=lambda g: (rank[g[0].action], g[0].name.casefold())
        ):
            a, qty = group[0], len(group)
            selling = a.action in (Action.FLEA, Action.TRADER)
            why_kept = a.where if a.action == Action.KEEP else ""
            t.insert(
                "",
                "end",
                text=a.name,
                values=(
                    qty,
                    "Yes" if a.action == Action.KEEP and a.requires_fir else "No",
                    a.action.title(),
                    a.where if selling else "",
                    rub(a.price),
                    rub(a.price * qty),
                    rub(a.per_slot),
                    need_summary(a.needs) or why_kept,
                ),
                tags=(a.action,),
            )

    def _sum_up(self, advice: list[Advice]):
        """E.g. "Sell 61 for 350 625 ₽   (Mechanic 145 498, Flea 101 663)   Keep 31"."""
        by_buyer: dict[str, list[int]] = {}  # buyer -> [items, roubles]
        for a in advice:
            if a.action in (Action.FLEA, Action.TRADER):
                total = by_buyer.setdefault(a.where, [0, 0])
                total[0] += 1
                total[1] += a.price
        buyers = [
            f"{buyer} {rub(value)}"
            for buyer, (_, value) in sorted(by_buyer.items(), key=lambda kv: -kv[1][1])
        ]
        n_sell = sum(n for n, _ in by_buyer.values())
        value = sum(v for _, v in by_buyer.values())
        n_keep = sum(a.action == Action.KEEP for a in advice)
        self.totals.set(
            f"Sell {n_sell} for {rub(value)} ₽"
            + (f"   ({', '.join(buyers)})" if buyers else "")
            + f"      Keep {n_keep}"
        )
