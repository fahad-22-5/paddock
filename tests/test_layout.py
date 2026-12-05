"""Old layouts keep working after widgets were merged (volume into Now playing; notes and
clipboard into one Text widget). Runs on any OS.

    python tests/test_layout.py
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from server.config import migrate_pages  # noqa: E402


def w(id_, type_, wd=4, ht=2, **kw):
    return {"id": id_, "kind": "widget", "type": type_, "w": wd, "h": ht, **kw}


def test_volume_merges_into_now_playing():
    pages = [{"id": "a", "title": "A", "items": [w("m", "media", 5, 4), w("v", "volume", 3, 4)]},
             {"id": "b", "title": "B", "items": [w("v2", "volume", 2, 2)]}]
    assert migrate_pages(pages)
    assert [i["type"] for i in pages[0]["items"]] == ["media"]  # Now playing already there
    assert pages[1]["items"] == [w("v2", "media", 4, 2)]  # alone: becomes Now playing, at a size it has


def test_notes_and_clipboard_become_one_text_widget():
    pages = [{"id": "d", "title": "Desk", "items": [w("n", "notes", 5, 4), w("p", "power", 3, 2), w("c", "clipboard", 3, 2)]},
             {"id": "m", "title": "Macros", "items": [{"id": "t", "kind": "action", "action": "notes"}, w("c2", "clipboard", 4, 2)]}]
    assert migrate_pages(pages)
    desk = pages[0]["items"]
    assert [i["type"] for i in desk] == ["text", "power"]  # the bigger one stays, opening on its tab
    assert desk[0]["options"] == {"tab": "notes"} and (desk[0]["w"], desk[0]["h"]) == (5, 4)
    macros = pages[1]["items"]
    assert macros[0] == {"id": "t", "kind": "action", "action": "notes"}  # a shortcut called "notes" is untouched
    assert macros[1]["type"] == "text" and macros[1]["options"] == {"tab": "clipboard"}


def test_migration_is_idempotent_and_leaves_new_layouts_alone():
    for name in ("config.example.json", "config.example.macos.json"):
        pages = json.loads((ROOT / name).read_text("utf-8"))["pages"]
        before = copy.deepcopy(pages)
        assert not migrate_pages(pages), f"{name} still has merged widgets"
        assert pages == before


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  PASS  {name}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            import traceback

            print(f"  FAIL  {name}: {e!r}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
