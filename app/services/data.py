"""Loads the JSON knowledge bases shipped in app/data."""
import json
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@lru_cache(maxsize=None)
def load_json(name):
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)
