"""The player's quest and hideout progress from TarkovTracker."""

from .net import get_json

API = "https://api.tarkovtracker.org"
TOKEN_MODES = {"PVP_": "pvp", "PVE_": "pve", "SZN_": "seasonal"}


def fetch_progress(token: str, mode: str = "regular") -> dict | None:
    """Progress for the selected mode, or None without a token."""
    if not token:
        return None
    expected = {"regular": "pvp", "pve": "pve", "pvp-season": "seasonal"}[mode]
    token_mode = next(
        (
            game_mode
            for prefix, game_mode in TOKEN_MODES.items()
            if token.startswith(prefix)
        ),
        None,
    )
    if token_mode != expected:
        raise ValueError(
            f"TarkovTracker token mode is {token_mode or 'unknown'}, expected {expected}"
        )
    response = get_json(f"{API}/progress", token)
    actual = response.get("meta", {}).get("gameMode")
    if actual is not None and actual != expected:
        raise ValueError(f"TarkovTracker token mode is {actual!r}, expected {expected}")
    if response.get("success") is not True or not isinstance(
        response.get("data"), dict
    ):
        raise ValueError("TarkovTracker returned an invalid progress response")
    return response["data"]
