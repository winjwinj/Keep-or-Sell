import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from keep_or_sell.app import App
from keep_or_sell.storage import DEFAULTS
from keep_or_sell.ui.settings_form import SettingsForm


class ModeSelection(unittest.TestCase):
    def test_seasonal_mode_round_trips_through_the_settings_form(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        root.withdraw()
        self.addCleanup(root.destroy)
        form = SettingsForm(root, dict(DEFAULTS), lambda: None)
        form.mode.set("PvP Seasonal")
        self.assertEqual(form.values()["mode"], "pvp-season")
        form = SettingsForm(root, {**DEFAULTS, "mode": "pvp-season"}, lambda: None)
        self.assertEqual(form.mode.get(), "PvP Seasonal")

    def test_mode_change_during_load_schedules_new_load_and_discards_old_result(self):
        app = App.__new__(App)
        app.busy = True
        app.pending_reload = None
        app.settings = {"mode": "pvp-season", "tracker_token": "", "hotkey": "F8"}
        app.game = "old game"
        app.status = Mock()
        with patch("keep_or_sell.app.threading.Thread") as thread:
            app._load(force=False)
            app._handle("loaded", "stale", None, None, None, ("regular", ""))
        self.assertEqual(app.game, "old game")
        self.assertTrue(app.busy)
        self.assertEqual(thread.call_args.kwargs["args"][1]["mode"], "pvp-season")
        thread.return_value.start.assert_called_once()

    def test_failed_mode_change_cannot_scan_with_previous_mode(self):
        app = App.__new__(App)
        app.busy = False
        app.advisor = object()
        app.loaded_source = ("regular", "")
        app.settings = {"mode": "pvp-season", "tracker_token": ""}
        app.status = Mock()
        app.scan()
        app.status.set.assert_called_once_with(
            "Current mode or token failed to load; refresh to retry."
        )


if __name__ == "__main__":
    unittest.main()
