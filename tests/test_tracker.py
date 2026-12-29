import unittest
from unittest.mock import patch

from keep_or_sell import tracker


class ProgressMode(unittest.TestCase):
    def test_only_uses_progress_for_the_selected_mode(self):
        for mode, token in (
            ("regular", "PVP_example"),
            ("pve", "PVE_example"),
            ("pvp-season", "SZN_example"),
        ):
            with (
                self.subTest(mode=mode),
                patch.object(
                    tracker,
                    "get_json",
                    return_value={
                        "success": True,
                        "meta": {"self": "user"},
                        "data": {"playerLevel": 20},
                    },
                ),
            ):
                self.assertEqual(
                    tracker.fetch_progress(token, mode), {"playerLevel": 20}
                )

    def test_mismatched_or_unknown_token_prefix_is_rejected_without_request(self):
        for token in ("PVP_example", "unknown"):
            with (
                self.subTest(token=token),
                patch.object(tracker, "get_json") as get_json,
                self.assertRaisesRegex(ValueError, "expected seasonal"),
            ):
                tracker.fetch_progress(token, "pvp-season")
            get_json.assert_not_called()

    def test_conflicting_response_mode_is_rejected(self):
        with (
            patch.object(
                tracker,
                "get_json",
                return_value={
                    "success": True,
                    "meta": {"gameMode": "pvp"},
                    "data": {},
                },
            ),
            self.assertRaisesRegex(ValueError, "expected seasonal"),
        ):
            tracker.fetch_progress("SZN_example", "pvp-season")

    def test_invalid_progress_response_is_rejected(self):
        for response in (
            {"success": False, "data": {}},
            {"success": True, "data": None},
        ):
            with (
                self.subTest(response=response),
                patch.object(tracker, "get_json", return_value=response),
                self.assertRaisesRegex(ValueError, "invalid progress response"),
            ):
                tracker.fetch_progress("SZN_example", "pvp-season")


if __name__ == "__main__":
    unittest.main()
