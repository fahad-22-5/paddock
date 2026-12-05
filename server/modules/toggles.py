"""On/off shortcuts: shortcut tiles that know their state ("Mute · On").

A toggle is an action in config.json:
    {"type": "toggle", "label": "Teams mute", "source": "remembered",
     "on": {"type": "keys", "keys": "ctrl+shift+m"}, "off": {...optional, default: same as on},
     "on_text": "Muted", "off_text": "Unmuted"}
Sources:
  * remembered: PadDock remembers the last state (data/toggles.json) and runs "on" or "off".
  * mic, speaker: Windows' microphone / speaker mute (live: always true, even if changed on the PC).
  * capslock, numlock: the keyboard's lock state (live).

Topic "toggles": {action id: {"on": bool, "live": bool}}, refreshed every second while watched.
"""
from __future__ import annotations

import asyncio
import json

from ..paths import DATA_DIR
from ..platform import IS_WINDOWS
from .base import ActionError, ComThread, Module, action

STATE_PATH = DATA_DIR / "toggles.json"
LIVE = ("mic", "speaker", "capslock", "numlock")
SOURCES = ("remembered", *LIVE)
SUB_TYPES = ("keys", "text", "steps", "shell", "url", "exe", "app", "folder")
DEFAULT_TEXT = {"mic": ("Live", "Muted"), "speaker": ("On", "Muted"), "capslock": ("Off", "On"), "numlock": ("Off", "On"),
                "remembered": ("Off", "On")}


def state_texts(a: dict) -> tuple[str, str]:
    off, on = DEFAULT_TEXT.get(a.get("source", "remembered"), ("Off", "On"))
    return (a.get("off_text") or off)[:20], (a.get("on_text") or on)[:20]


class TogglesModule(Module):
    name = "toggles"

    async def start(self) -> None:
        self._state: dict[str, bool] = {}
        try:
            self._state = {k: bool(v) for k, v in json.loads(STATE_PATH.read_text("utf-8")).items()}
        except (OSError, ValueError, AttributeError):
            pass
        self.com = ComThread("toggles") if IS_WINDOWS else None
        self.ctx.executors["toggle"] = self.run_toggle
        self.spawn(self.poll("toggles", 1.0, self._sample))

    # ---- state ---------------------------------------------------------------
    def _toggles(self) -> dict[str, dict]:
        return {aid: a for aid, a in (self.config.get("actions") or {}).items() if isinstance(a, dict) and a.get("type") == "toggle"}

    def _save(self) -> None:
        known = self._toggles()
        self._state = {k: v for k, v in self._state.items() if k in known}
        tmp = STATE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._state, indent=2), "utf-8")
        tmp.replace(STATE_PATH)

    def _live(self, source: str) -> bool | None:
        """The live state from Windows (runs on the COM thread)."""
        if not IS_WINDOWS:
            return None
        if source in ("capslock", "numlock"):
            import ctypes

            return bool(ctypes.windll.user32.GetKeyState(0x14 if source == "capslock" else 0x90) & 1)
        ev = self._endpoint(source)
        return bool(ev.GetMute()) if ev else None

    @staticmethod
    def _endpoint(source: str):
        from pycaw.pycaw import AudioUtilities

        dev = AudioUtilities.GetMicrophone() if source == "mic" else AudioUtilities.GetSpeakers()
        if dev is None:
            return None
        if hasattr(dev, "EndpointVolume"):
            return dev.EndpointVolume
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import IAudioEndpointVolume

        # The microphone comes back as a raw IMMDevice. Ask for the interface with
        # QueryInterface (which counts the reference); ctypes.cast would make a second
        # pointer that gets released twice and crashes the process.
        return dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None).QueryInterface(IAudioEndpointVolume)

    def _read_all(self) -> dict:
        out = {}
        for aid, a in self._toggles().items():
            src = a.get("source", "remembered")
            if src in LIVE:
                try:
                    on = self._live(src)
                except Exception:
                    on = None
                out[aid] = {"on": bool(on), "live": True, "unavailable": on is None}
            else:
                out[aid] = {"on": self._state.get(aid, False), "live": False}
        return out

    async def _sample(self):
        if not self._toggles():
            return {}
        return await self.com.run(self._read_all) if self.com else self._read_all()

    async def _publish(self) -> None:
        self.hub.publish("toggles", await self._sample())

    # ---- running a toggle ------------------------------------------------------
    async def run_toggle(self, a: dict) -> None:
        aid = a.get("_id")
        src = a.get("source", "remembered")
        if src == "remembered":
            new = not self._state.get(aid, False)
            sub = a.get("on") if new else (a.get("off") or a.get("on"))
            if not isinstance(sub, dict) or sub.get("type") not in SUB_TYPES:
                raise ActionError("This toggle has nothing to run. Edit it in the PC console.")
            fn = self.ctx.executors.get(sub["type"])
            if fn is None:
                raise ActionError(f"Unknown action type “{sub['type']}”.")
            await fn(sub)
            self._state[aid] = new
            self._save()
        elif src in ("mic", "speaker"):
            if not self.com:
                raise ActionError("This toggle needs Windows.")

            def flip():
                ev = self._endpoint(src)
                if ev is None:
                    raise ActionError("No microphone." if src == "mic" else "No audio output device.")
                ev.SetMute(0 if ev.GetMute() else 1, None)

            await self.com.run(flip)
        elif src in ("capslock", "numlock"):
            from .macros import press_keys

            await asyncio.to_thread(press_keys, src)  # "capslock" / "numlock" are known key names
        else:
            raise ActionError("Unknown toggle.")
        await self._publish()

    @action
    async def set_state(self, args, client):
        """Correct a remembered toggle's state without running anything (after it drifted)."""
        aid = args.get("id")
        a = self._toggles().get(aid) if isinstance(aid, str) else None
        if not a:
            raise ActionError("That toggle isn't there any more.")
        if a.get("source", "remembered") != "remembered":
            raise ActionError("This toggle shows Windows' own state, so it's always right.")
        self._state[aid] = bool(args.get("on"))
        self._save()
        await self._publish()
        return True
