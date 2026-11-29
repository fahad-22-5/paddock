"""Album art must follow the song, even when the player swaps the picture in after the
title (the "cover is one song behind" bug). Runs on any OS.

    python tests/test_album_art.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from server.hub import Hub  # noqa: E402
from server.modules import album_art  # noqa: E402
from server.modules.album_art import ArtTracker  # noqa: E402
from server.modules.base import Context  # noqa: E402


class FakeConfig:
    def get(self, key, default=None):
        return {"media": {"online_art": False}}.get(key, default)


# ---- the tracker on its own --------------------------------------------------------
def test_tracker_waits_for_the_new_cover():
    t, now = ArtTracker(), 0.0
    k1 = ("app", "Song 1", "A", "Album 1")
    assert t.needs_check(k1, now) and t.accept("art1", now)  # first song: show at once
    k2 = ("app", "Song 2", "A", "Album 2")
    assert t.needs_check(k2, now + 1)
    assert not t.accept("art1", now + 1)  # title changed, picture still song 1's: wait
    assert t.needs_check(k2, now + 2) and t.accept("art2", now + 2)  # real cover arrives
    assert not t.accept("art2", now + 3)  # unchanged: nothing to do


def test_tracker_same_album_shows_shared_cover():
    t = ArtTracker()
    t.needs_check(("app", "Track 1", "A", "Same Album"), 0)
    t.accept("cover", 0)
    t.needs_check(("app", "Track 2", "A", "Same Album"), 1)
    assert t.accept("cover", 1)  # same album, same cover: legitimate, show right away


def test_tracker_gives_up_waiting():
    t = ArtTracker()
    t.needs_check(("app", "S1", "A", "X"), 0)
    t.accept("art1", 0)
    t.needs_check(("app", "S2", "A", "Y"), 1)
    assert not t.accept("art1", 2)
    later = 1 + ArtTracker.SETTLE_SECONDS + 1
    assert t.needs_check(("app", "S2", "A", "Y"), later) and t.accept("art1", later)  # player never changed it


def test_tracker_no_art_players():
    t = ArtTracker()  # e.g. Apple Music via AppleScript: never has a picture
    for i in range(3):
        t.needs_check(("Music", f"S{i}", "A", f"Album {i}"), i)
        assert t.accept(ArtTracker.NONE, i)  # each track still gets a (cleared) update
    # a track whose picture shows up only after a moment
    t2 = ArtTracker()
    t2.needs_check(("app", "S1", "A", "X"), 0)
    t2.accept("art1", 0)
    t2.needs_check(("app", "S2", "A", "Y"), 1)
    assert not t2.accept(ArtTracker.NONE, 1)  # no picture yet: wait instead of blanking
    assert t2.accept("art2", 2)


# ---- the real media modules, with a fake player ---------------------------------------
PLAYLIST = [(f"Song {i}", "Artist", f"Album {i}") for i in range(1, 5)]


def run_playlist(make_module, set_track):
    """Play 4 songs; each title shows up one sample before its picture.
    Returns the list of pictures published to the dock."""
    published = []
    hub = Hub()
    real_publish = hub.publish
    hub.publish = lambda topic, data, cache=True: (published.append(data.get("src")) if topic == "media_art" else None, real_publish(topic, data, cache))
    m = make_module(Context(hub=hub, config=FakeConfig(), devices=None, pairing=None))
    real_prepare = album_art.prepare_thumbnail
    album_art.prepare_thumbnail = lambda raw: (None, raw.decode())  # picture bytes "art:Song N" -> src
    try:
        previous_art = None
        for title, artist, album in PLAYLIST:
            art = f"art:{title}".encode()
            # sample 1: the app already reports the new title, but still the old picture
            asyncio.run(set_track(m, title, artist, album, previous_art or art))
            # samples 2-3: the new picture has arrived
            asyncio.run(set_track(m, title, artist, album, art))
            asyncio.run(set_track(m, title, artist, album, art))
            previous_art = art
    finally:
        album_art.prepare_thumbnail = real_prepare
    return [p for p in published if p is not None]


def test_windows_module_follows_the_song():
    from server.modules import media

    def make(ctx):
        m = media.MediaModule(ctx)
        m._art = ArtTracker()
        return m

    async def set_track(m, title, artist, album, art_bytes):
        async def read(_thumb):
            return art_bytes
        m._read_thumbnail = read
        await m._update_art(("Chrome._crx_x", title, artist, album), object())

    shown = run_playlist(make, set_track)
    assert shown == ["art:Song 1", "art:Song 2", "art:Song 3", "art:Song 4"], shown


def test_mac_module_follows_the_song():
    from server.modules.mac import media

    def make(ctx):
        m = media.MediaModule(ctx)
        m._art = ArtTracker()
        return m

    async def set_track(m, title, artist, album, art_bytes):
        await m._update_art(("system", title, artist, album), {"art_data": art_bytes, "art_url": None})

    shown = run_playlist(make, set_track)
    assert shown == ["art:Song 1", "art:Song 2", "art:Song 3", "art:Song 4"], shown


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
