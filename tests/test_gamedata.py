import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

from keep_or_sell import gamedata
from keep_or_sell.advisor import Action, Advisor, collect_needs, flea_fee


def endpoints(mode, name, ttl):
    task = {
        "id": "removed",
        "name": "removed name",
        "objectives": [{"id": "o1", "type": "giveItem", "items": ["fuel"], "count": 4}],
    }
    data = {
        "items": {"fleaMarket": {}, "items": {}},
        "traders": {},
        "tasks": {
            "tasks": {
                "removed": task,
                "open": {**task, "id": "open", "name": "open name"},
                "unknown": {**task, "id": "unknown", "name": "unknown name"},
            }
        },
        "hideout": {},
    }
    return copy.deepcopy(data[name]), {"open name": "Open quest"}


class QuestFlags(unittest.TestCase):
    def test_removed_quest_does_not_contribute_needs_in_either_mode(self):
        flags = {
            "schemaVersion": 2,
            "quests": [
                {"id": "removed", "removedFromGame": True},
                {"id": "open"},
            ],
        }
        with (
            patch.object(gamedata, "_endpoint", side_effect=endpoints),
            patch.object(gamedata, "_cached", return_value=flags) as cached,
        ):
            for mode in ("regular", "pve"):
                with self.subTest(mode=mode):
                    game = gamedata.GameData(mode)
                    self.assertEqual(set(game.tasks), {"open", "unknown"})
                    needs = collect_needs(game, None)["fuel"]
                    self.assertEqual(
                        [need.source for need in needs], ["Open quest", "unknown name"]
                    )
            self.assertEqual(cached.call_count, 2)
            cached.assert_called_with(
                "quest_flags", gamedata.QUEST_FLAGS_URL, gamedata.TASKS_TTL
            )

    def test_invalid_quest_data_is_rejected(self):
        for data in (
            {},
            {"schemaVersion": 3, "quests": [{"id": "a"}]},
            {"schemaVersion": 2, "quests": []},
            {"schemaVersion": 2, "quests": [{"id": "a", "removedFromGame": "yes"}]},
            {"schemaVersion": 2, "quests": [{"removedFromGame": True}]},
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                gamedata._removed_quest_ids(data)

    def test_expired_cached_flags_are_available_when_source_is_offline(self):
        flags = {"schemaVersion": 2, "quests": [{"id": "a", "removedFromGame": True}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            with (
                patch.object(gamedata, "data_dir", return_value=path),
                patch.object(
                    gamedata,
                    "get_json",
                    side_effect=[flags, requests.ConnectionError("offline")],
                ),
            ):
                self.assertEqual(gamedata._cached("flags", "url", 1), flags)
                os.utime(path / "flags.json", (1, 1))
                self.assertEqual(
                    gamedata._removed_quest_ids(gamedata._cached("flags", "url", 1)),
                    {"a"},
                )


class SeasonalPrices(unittest.TestCase):
    def test_currency_quotes_are_converted_without_using_regular_item_prices(self):
        items = {
            "euro": {"basePrice": 127},
            "dollar": {"basePrice": 121},
            "item": {"lastLowPrice": 50000, "avg24hPrice": 60000},
            "unknown": {"lastLowPrice": 70000, "avg24hPrice": 80000},
        }
        data = {
            "currencies": {"RUB": "rouble", "EUR": "euro", "USD": "dollar"},
            "prices": {
                "item": {
                    "EUR": {"lastLowPrice": 100, "avg24hPrice": 120},
                    "USD": {"lastLowPrice": 90, "avg24hPrice": 130},
                    "RUB": {"lastLowPrice": 1, "avg24hPrice": 1},
                }
            },
        }
        gamedata._seasonal_flea_prices(
            items, {"allowedCurrencies": ["EUR", "USD"]}, data
        )
        self.assertEqual(items["item"]["lastLowPrice"], 10890)
        self.assertEqual(items["item"]["avg24hPrice"], 15240)
        self.assertIsNone(items["unknown"]["lastLowPrice"])
        self.assertIsNone(items["unknown"]["avg24hPrice"])

    def test_missing_currency_rate_fails_instead_of_mispricing(self):
        with self.assertRaisesRegex(ValueError, "EUR"):
            gamedata._seasonal_flea_prices(
                {}, {"allowedCurrencies": ["EUR"]}, {"currencies": {}, "prices": {}}
            )

    def test_seasonal_game_data_uses_seasonal_price_endpoint(self):
        flags = {
            "schemaVersion": 2,
            "quests": [{"id": "removed", "removedFromGame": True}],
        }
        item = {
            "id": "item",
            "name": "item",
            "shortName": "item",
            "types": [],
            "basePrice": 10000,
            "lastLowPrice": 90000,
        }
        euro = {
            "id": "euro",
            "name": "euro",
            "shortName": "euro",
            "types": [],
            "basePrice": 127,
        }
        items = {
            "fleaMarket": {"allowedCurrencies": ["EUR"], "minPlayerLevel": 1},
            "items": {"item": item, "euro": euro},
        }
        prices = {
            "data": {
                "currencies": {"EUR": "euro"},
                "prices": {"item": {"EUR": {"lastLowPrice": 100}}},
            }
        }

        def endpoint(mode, name, ttl):
            self.assertEqual(mode, "pvp-season")
            return (
                (copy.deepcopy(items), {})
                if name == "items"
                else endpoints(mode, name, ttl)
            )

        def cache(name, url, ttl):
            if name == "quest_flags":
                return flags
            self.assertEqual(name, "pvp-season_prices")
            self.assertEqual(url, f"{gamedata.API}/pvp-season/prices")
            self.assertEqual(ttl, 0)
            return prices

        with (
            patch.object(gamedata, "_endpoint", side_effect=endpoint),
            patch.object(gamedata, "_cached", side_effect=cache),
        ):
            game = gamedata.GameData("pvp-season", force=True)
        self.assertEqual(game.items["item"]["lastLowPrice"], 12700)
        self.assertEqual(game.flea["minPlayerLevel"], 1)
        self.assertNotIn("removed", game.tasks)
        advice = Advisor(game, settings={"ammo_keep": "off"}).advise([("item", None)])[
            0
        ]
        self.assertEqual(advice.action, Action.FLEA)
        self.assertEqual(advice.flea_net, 12700 - flea_fee(12700, 10000, 0.05, 0.05))


if __name__ == "__main__":
    unittest.main()
