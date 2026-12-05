"""Open windows and pinned apps on the PC, for the dock's bottom bar (Windows only).

Topic "windows": {"items": [...]} in taskbar order: pinned apps first (their open windows,
or the closed pin), then the windows of unpinned apps. A window item has
{id, title, app, exe, key, min, max, front, audio, pin?}; a closed pin has
{pin, app, key, closed: true}. "audio" is "playing", "muted" or null.

Pins live in config.json under taskbar.pins. A device can pin an app only from one of its
open windows (or import the Windows taskbar's pins), so it can't add arbitrary programs.
Every action takes an id from the current list; anything else is refused.
"""
from __future__ import annotations

import asyncio
import os
import secrets
import time

from fastapi import APIRouter
from fastapi.responses import Response

from .. import win32
from .base import ActionError, Module, action

POLL_SECONDS = 0.8
SAMPLE_TIMEOUT = 10  # a window that never answers mustn't freeze the bar for good
PLAYING_HOLD = 2.5  # seconds a window keeps its "playing" badge through short silences
# Friendlier names than some programs give themselves.
NICE_NAMES = {"explorer.exe": "File Explorer"}


class WindowsModule(Module):
    name = "windows"

    async def start(self) -> None:
        self._order: list[int] = []
        self._wins: dict[int, dict] = {}  # id -> full window info (with path and app id)
        self._icons: dict[str, bytes | None] = {}
        self._heard: dict[str, float] = {}  # exe -> last time it made sound
        self._kick = asyncio.Event()
        self.config.on_change(lambda _data: self._kick.set())  # pins changed (here or in config.json)
        self.spawn(self._loop())

    # ---- pins --------------------------------------------------------------
    def _pins(self) -> list[dict]:
        pins = (self.config.get("taskbar") or {}).get("pins") or []
        return [p for p in pins if isinstance(p, dict) and isinstance(p.get("id"), str)][: win32.MAX_PINS]

    def _save_pins(self, pins: list[dict]) -> None:
        self.config.update(lambda d: d.setdefault("taskbar", {}).__setitem__("pins", pins[: win32.MAX_PINS]))

    def _pin(self, pin_id) -> dict:
        p = next((p for p in self._pins() if p["id"] == pin_id), None) if isinstance(pin_id, str) else None
        if not p:
            raise ActionError("That app isn't pinned any more.")
        return p

    # ---- sound ---------------------------------------------------------------
    def _audio(self) -> dict[str, str]:
        """exe -> "playing" or "muted", from the PC's audio sessions."""
        try:
            from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
        except ImportError:
            return {}
        win32._shell()  # COM on this worker thread
        now, state = time.monotonic(), {}
        try:
            sessions = AudioUtilities.GetAllSessions()
        except Exception:
            return {}
        for s in sessions:
            try:
                proc = s.Process
                if proc is None:
                    continue
                exe = proc.name().lower()
                peak = s._ctl.QueryInterface(IAudioMeterInformation).GetPeakValue()
                muted = bool(s.SimpleAudioVolume.GetMute())
            except Exception:
                continue  # the session ended while we looked
            st = state.setdefault(exe, {"muted": True})
            st["muted"] = st["muted"] and muted
            if peak > 0.001:
                self._heard[exe] = now
        out = {}
        for exe, st in state.items():
            if st["muted"]:
                out[exe] = "muted"
            elif now - self._heard.get(exe, -99) < PLAYING_HOLD:
                out[exe] = "playing"
        return out

    def _set_app_mute(self, exe: str, muted: bool) -> int:
        from pycaw.pycaw import AudioUtilities

        win32._shell()
        n = 0
        for s in AudioUtilities.GetAllSessions():
            try:
                if s.Process is not None and s.Process.name().lower() == exe:
                    s.SimpleAudioVolume.SetMute(1 if muted else 0, None)
                    n += 1
            except Exception:
                continue
        return n

    # ---- live list -------------------------------------------------------
    def _sample(self) -> dict:
        wins = win32.list_windows()
        audio = self._audio()
        for w in wins:
            w["app"] = NICE_NAMES.get(w["exe"], w["app"])
            w["audio"] = audio.get(w["exe"])
        by_id = {w["id"]: w for w in wins}
        self._order = win32.stable_order(self._order, list(by_id))
        ordered = [by_id[h] for h in self._order]
        self._wins = by_id
        items = win32.taskbar_items(self._pins(), ordered)
        public = [{k: v for k, v in it.items() if k not in ("path", "app_id")} for it in items]
        return {"items": public}

    async def _loop(self) -> None:
        last = None
        while True:
            if not self.hub.subscribers("windows"):
                await self.hub.wait_for_subscribers("windows")
                last = None
            try:
                data = await asyncio.wait_for(asyncio.to_thread(self._sample), SAMPLE_TIMEOUT)
                if data != last:
                    self.hub.publish("windows", data)
                    last = data
            except asyncio.CancelledError:
                raise
            except asyncio.TimeoutError:
                # The stuck call keeps its thread; the next look runs on another one.
                self.log.warning("Listing windows took over %d s (a window isn't responding); trying again", SAMPLE_TIMEOUT)
            except Exception:
                self.log.exception("Listing windows failed")
                await asyncio.sleep(3)
            self._kick.clear()
            try:
                await asyncio.wait_for(self._kick.wait(), timeout=POLL_SECONDS)
                await asyncio.sleep(0.15)  # let the window finish moving before we look again
            except asyncio.TimeoutError:
                pass

    # ---- window actions ------------------------------------------------------
    async def _run(self, args, fn, *extra):
        hwnd = args.get("id")
        info = await asyncio.to_thread(win32.window_info, hwnd if isinstance(hwnd, int) else -1)
        if not info:
            self._kick.set()
            raise ActionError("That window isn't open any more.")
        try:
            result = await asyncio.to_thread(fn, hwnd, *extra)
        except win32.AdminWindow:
            raise ActionError(f"{NICE_NAMES.get(info['exe'], info['app'])} runs as administrator, so Windows doesn't let PadDock control it.")
        except OSError as e:
            raise ActionError(str(e) or "Windows refused.")
        finally:
            self._kick.set()
        return info, result

    @action
    async def activate(self, args, client):
        """A tap: bring the window to the front, or minimise it if it already is."""
        hwnd = args.get("id")
        info = await asyncio.to_thread(win32.window_info, hwnd if isinstance(hwnd, int) else -1)
        if info and info["front"] and not info["min"]:
            await self._run(args, win32.minimize)
            return "minimized"
        await self.focus(args, client)
        return "front"

    @action
    async def focus(self, args, client):
        info, ok = await self._run(args, win32.focus)
        if not ok:
            raise ActionError(f"Windows didn't let {info['app']} come to the front. Try again, or click it on the PC once.")
        return True

    @action
    async def minimize(self, args, client):
        await self._run(args, win32.minimize)
        return True

    @action
    async def maximize(self, args, client):
        _, maximized = await self._run(args, win32.toggle_maximize)
        return {"max": maximized}

    @action
    async def snap(self, args, client):
        side = args.get("side")
        if side not in ("left", "right"):
            raise ActionError("Snap left or right.")
        await self._run(args, win32.snap, side)
        return True

    @action
    async def close(self, args, client):
        info, _ = await self._run(args, win32.close)
        self.log.info("%s closed window of %s", client.device.name, info["exe"])
        return True

    @action
    async def mute(self, args, client):
        """Mute or unmute the app a window belongs to (all of its sound, e.g. the whole browser)."""
        hwnd = args.get("id")
        info = await asyncio.to_thread(win32.window_info, hwnd if isinstance(hwnd, int) else -1)
        if not info:
            raise ActionError("That window isn't open any more.")
        n = await asyncio.to_thread(self._set_app_mute, info["exe"], bool(args.get("muted")))
        self._kick.set()
        if not n:
            raise ActionError(f"{NICE_NAMES.get(info['exe'], info['app'])} isn't playing sound.")
        return True

    # ---- pin actions ---------------------------------------------------------
    @action
    async def launch(self, args, client):
        p = self._pin(args.get("pin"))
        try:
            await asyncio.to_thread(win32.launch_pin, p)
        except OSError as e:
            raise ActionError(f"Couldn't open {p.get('name', 'the app')}: {e}")
        self._kick.set()
        return True

    @action
    async def pin(self, args, client):
        """Pin the app of an open window (the only way a device can add a pin)."""
        hwnd = args.get("id")
        w = self._wins.get(hwnd) if isinstance(hwnd, int) else None
        if not w or not await asyncio.to_thread(win32.window_info, hwnd):
            raise ActionError("That window isn't open any more.")
        pins = self._pins()
        if any(win32.pin_matches(p, w) for p in pins):
            raise ActionError(f"{w['app']} is already pinned.")
        if len(pins) >= win32.MAX_PINS:
            raise ActionError(f"Up to {win32.MAX_PINS} apps can be pinned.")
        pins.append({"id": secrets.token_hex(4), "name": w["app"][:60], "app_id": w.get("app_id", ""),
                     "exe": w["exe"], "path": w.get("path", "")})
        self._save_pins(pins)
        return True

    @action
    async def unpin(self, args, client):
        p = self._pin(args.get("pin"))
        self._save_pins([x for x in self._pins() if x["id"] != p["id"]])
        return True

    @action
    async def import_pins(self, args, client):
        """Add the apps pinned to the Windows taskbar (skipping ones already pinned here)."""
        found = await asyncio.to_thread(win32.windows_taskbar_pins)
        pins = self._pins()
        added = 0
        for f in found:
            probe = {"app_id": f["app_id"], "exe": f["exe"]}
            if any(win32.pin_matches(p, probe) or (p.get("app_id") and p.get("app_id") == f["app_id"]) for p in pins):
                continue
            if len(pins) >= win32.MAX_PINS:
                break
            pins.append({"id": secrets.token_hex(4), **f})
            added += 1
        if added:
            self._save_pins(pins)
        return {"added": added, "found": len(found)}

    # ---- icons -------------------------------------------------------------
    async def _icon_png(self, key: str, app_id: str, path: str) -> bytes | None:
        if key not in self._icons:
            from ..icons import extract_png

            png = await asyncio.to_thread(win32.app_icon_png, app_id, 128) if app_id else None
            if not png and path and os.path.isfile(path):
                png = await asyncio.to_thread(extract_png, path, 0, 128)
            self._icons[key] = png
        return self._icons[key]

    def router(self):
        r = APIRouter()

        def png_response(png):
            if not png:
                return Response(status_code=404)
            return Response(png, media_type="image/png", headers={"cache-control": "private, max-age=86400"})

        @r.get("/icon/{hwnd}")
        async def icon(hwnd: int):
            # Only windows from the current list: a device can't name a file to read.
            # An installed web app (its own app id) gets its own icon, not its browser's.
            w = self._wins.get(hwnd)
            if not w:
                return Response(status_code=404)
            app_id, path = w.get("app_id", ""), w.get("path", "")
            return png_response(await self._icon_png(f"app:{app_id}" if app_id else path.lower(), app_id, path))

        @r.get("/pin-icon/{pin_id}")
        async def pin_icon(pin_id: str):
            p = next((p for p in self._pins() if p["id"] == pin_id), None)
            if not p:
                return Response(status_code=404)
            app_id, path = p.get("app_id", ""), p.get("path", "")
            return png_response(await self._icon_png(f"app:{app_id}" if app_id else path.lower(), app_id, path))

        return r
