# config.py
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).parent / "config.json"
DEFAULT_CONFIG = {
    "version": 1,
    "mealie_url": "",
    "mealie_api_token": "",
}


def load_config() -> dict:
    """Load config from file, or return defaults if it doesn't exist."""
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r") as f:
            config = json.load(f)
        # Merge with defaults for any missing keys
        for key, value in DEFAULT_CONFIG.items():
            config.setdefault(key, value)
        return config
    return dict(DEFAULT_CONFIG)


def save_config(config: dict) -> None:
    """Save config to file."""
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)


def is_configured() -> bool:
    """Check if Mealie URL and token are set."""
    config = load_config()
    return bool(config.get("mealie_url") and config.get("mealie_api_token"))
