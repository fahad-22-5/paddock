"""config.json: server settings, page layout and the action catalogue.

The file is the single source of truth. It is re-read automatically when you edit it
by hand while the server runs, and written atomically when the dock saves a layout.
"""
from __future__ import annotations

import copy
import json
import logging
import os
import shutil
import threading
from typing import Any, Callable

from .paths import CONFIG_PATH, EXAMPLE_CONFIG_PATH

log = logging.getLogger("paddock.config")

DEFAULTS: dict[str, Any] = {
    "server": {"port": 8765, "setup_port": 8766, "bind": "auto", "https": True, "hostname": "paddock"},
    "appearance": {"accent": "#0a84ff"},
    "media": {"online_art": True},
    "weather": {"enabled": True, "name": "", "latitude": None, "longitude": None, "units": "celsius"},
    "pages": [],
    "actions": {},
}


# Widgets that were merged into others (see docs/REQUIREMENTS.md): the layout keeps working.
MEDIA_SIZES = {(4, 2), (5, 2), (3, 2), (5, 4), (4, 3), (3, 4), (6, 2), (8, 2)}
TEXT_SIZES = {(4, 3), (4, 2), (3, 2), (5, 4), (6, 2), (6, 3), (8, 2), (8, 4)}


def migrate_pages(pages: list) -> bool:
    """Update old layouts in place; returns True if anything changed.
    * "volume" is part of Now playing now: dropped where Now playing is on the same page,
      otherwise it becomes Now playing.
    * "notes" and "clipboard" became one "text" widget with two tabs: one per page, the
      bigger of the two, opening on its tab."""
    changed = False
    for page in pages if isinstance(pages, list) else []:
        items = page.get("items") if isinstance(page, dict) else None
        if not isinstance(items, list):
            continue
        widgets = [i for i in items if isinstance(i, dict) and i.get("kind") == "widget"]
        types = {i.get("type") for i in widgets}
        out = []
        text_done = False
        texts = [i for i in widgets if i.get("type") in ("notes", "clipboard")]
        keep_text = max(texts, key=lambda i: (i.get("w", 1) * i.get("h", 1)), default=None)
        for it in items:
            t = it.get("type") if isinstance(it, dict) and it.get("kind") == "widget" else None
            if t == "volume":
                changed = True
                if "media" in types:
                    continue
                size = (it.get("w"), it.get("h"))
                it = {**it, "type": "media", **({} if size in MEDIA_SIZES else {"w": 4, "h": 2})}
                types.add("media")
            elif t in ("notes", "clipboard"):
                changed = True
                if text_done or it is not keep_text:
                    continue
                size = (it.get("w"), it.get("h"))
                it = {**it, "type": "text", "options": {**(it.get("options") or {}), "tab": t},
                      **({} if size in TEXT_SIZES else {"w": 4, "h": 3})}
                text_done = True
            out.append(it)
        page["items"] = out
    return changed


def _merge(defaults: dict, data: dict) -> dict:
    out = copy.deepcopy(defaults)
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


class ConfigStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._data: dict[str, Any] = {}
        self._mtime = 0
        self.rev = 0  # bumps on every change; the console polls it
        self._listeners: list[Callable[[dict], None]] = []
        self._load()

    # ---- reading -------------------------------------------------------
    def _load(self) -> None:
        if not CONFIG_PATH.exists():
            shutil.copyfile(EXAMPLE_CONFIG_PATH, CONFIG_PATH)
            log.info("Created config.json from config.example.json")
        with open(CONFIG_PATH, encoding="utf-8") as f:
            raw = json.load(f)
        self._data = _merge(DEFAULTS, raw)
        self._mtime = CONFIG_PATH.stat().st_mtime_ns
        if migrate_pages(self._data.get("pages")):
            # Keep a copy of the old file once, then save the updated layout.
            backup = CONFIG_PATH.with_name("config.before-merge.json")
            if not backup.exists():
                shutil.copyfile(CONFIG_PATH, backup)
            tmp = CONFIG_PATH.with_suffix(".json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp, CONFIG_PATH)
            self._mtime = CONFIG_PATH.stat().st_mtime_ns
            log.info("Updated the layout: volume is part of Now playing, notes and clipboard are one widget")

    @property
    def data(self) -> dict[str, Any]:
        """A deep copy; mutate it freely."""
        with self._lock:
            return copy.deepcopy(self._data)

    def get(self, section: str, default: Any = None) -> Any:
        with self._lock:
            return copy.deepcopy(self._data.get(section, default))

    # ---- writing -------------------------------------------------------
    def update(self, mutate: Callable[[dict], None]) -> dict:
        """Apply `mutate` to a copy, write it atomically, then notify listeners."""
        with self._lock:
            data = copy.deepcopy(self._data)
            mutate(data)
            tmp = CONFIG_PATH.with_suffix(".json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp, CONFIG_PATH)
            self._data = data
            self.rev += 1
            self._mtime = CONFIG_PATH.stat().st_mtime_ns
        self._notify()
        return self.data

    def check_for_external_edit(self) -> bool:
        """Reload if config.json changed on disk. Returns True if it did."""
        try:
            mtime = CONFIG_PATH.stat().st_mtime_ns
        except FileNotFoundError:
            return False
        if mtime == self._mtime:
            return False
        try:
            with self._lock:
                self._load()
        except (json.JSONDecodeError, OSError) as e:
            self._mtime = mtime  # don't spam the log; wait for the next save
            log.error("config.json has an error and was not reloaded: %s", e)
            return False
        self.rev += 1
        log.info("config.json changed on disk; reloaded")
        self._notify()
        return True

    def on_change(self, fn: Callable[[dict], None]) -> None:
        self._listeners.append(fn)

    def _notify(self) -> None:
        data = self.data
        for fn in self._listeners:
            try:
                fn(data)
            except Exception:  # a broken listener must not break saving
                log.exception("config listener failed")
