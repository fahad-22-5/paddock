"""Top processes, for the system monitor's popup (Windows only for now).

Topic "processes": {"cpu": [...], "mem": [...]}: the top apps by CPU and by memory, grouped by
program like Task Manager ({key, name, count, cpu, mem, protected}). Sampled every 2 seconds
only while someone has the popup open.

End task (by group key, from the current list): the app's windows are asked to close first,
as their close buttons would, and whatever is still running a few seconds later is ended.
Windows' core processes and PadDock itself are never ended.
"""
from __future__ import annotations

import asyncio
import os
import time

import psutil
from fastapi import APIRouter
from fastapi.responses import Response

from .. import win32
from .base import ActionError, Module, action

TOP = 10
# Ending these would crash or log out Windows (or stop PadDock).
PROTECTED = {
    "system", "system idle process", "registry", "memory compression", "secure system", "smss.exe", "csrss.exe",
    "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe", "lsaiso.exe", "svchost.exe", "dwm.exe",
    "fontdrvhost.exe", "sihost.exe", "ctfmon.exe", "explorer.exe", "spoolsv.exe", "audiodg.exe", "conhost.exe",
    "runtimebroker.exe", "searchhost.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe",
    "textinputhost.exe", "taskhostw.exe", "wudfhost.exe", "msmpeng.exe", "nissrv.exe", "securityhealthservice.exe",
    "paddock.exe",
}


def group_processes(rows: list[dict], own_exe: str) -> list[dict]:
    """[{exe, name, cpu, mem}] per process -> one entry per program, like Task Manager."""
    groups: dict[str, dict] = {}
    for r in rows:
        key = (r["exe"] or "").lower()
        if not key or key == "system idle process":
            continue
        g = groups.setdefault(key, {"key": key, "name": r["name"], "count": 0, "cpu": 0.0, "mem": 0})
        g["count"] += 1
        g["cpu"] += r["cpu"]
        g["mem"] += r["mem"]
    for g in groups.values():
        g["cpu"] = round(g["cpu"], 1)
        g["protected"] = g["key"] in PROTECTED or g["key"] == own_exe
    return list(groups.values())


def top(groups: list[dict], by: str, n: int = TOP) -> list[dict]:
    return sorted(groups, key=lambda g: g[by], reverse=True)[:n]


class ProcessesModule(Module):
    name = "processes"

    async def start(self) -> None:
        self._prev: dict[int, int] = {}  # pid -> CPU time (100 ns) at the last sample
        self._prev_at = 0.0
        self._paths: dict[str, str] = {}  # group key -> program file (for names and icons)
        self._names: dict[str, str] = {}
        self._cores = psutil.cpu_count() or 1
        try:
            self._own = psutil.Process(os.getpid()).name().lower()
        except psutil.Error:
            self._own = ""
        self.spawn(self.poll("processes", 2.0, lambda: asyncio.to_thread(self._sample)))

    def _name(self, key: str, pid: int, fallback: str) -> str:
        """The program's own name ("Google Chrome"), looked up once per program."""
        if key not in self._names:
            path = win32.process_path(pid)
            if path:
                self._paths[key] = path
            self._names[key] = win32.display_name(path) if path else (os.path.splitext(fallback)[0] or fallback)
        return self._names[key]

    def _sample(self) -> dict:
        # One system call for every process (like Task Manager); CPU % from the change in
        # CPU time since the last sample, as a share of the whole PC.
        now = time.monotonic()
        snap = win32.process_snapshot()
        wall = (now - self._prev_at) if self._prev_at else 0.0
        rows, seen, first_pid = [], {}, {}
        for pid, name, cpu_time, mem in snap:
            if not pid:
                continue
            before = self._prev.get(pid)
            cpu = (cpu_time - before) / (wall * 1e7 * self._cores) * 100 if wall and before is not None else 0.0
            seen[pid] = cpu_time
            key = name.lower()
            first_pid.setdefault(key, pid)
            rows.append({"exe": key, "name": name, "cpu": max(0.0, cpu), "mem": mem})
        self._prev, self._prev_at = seen, now
        groups = group_processes(rows, self._own)
        result = {"cpu": top(groups, "cpu"), "mem": top(groups, "mem")}
        for g in result["cpu"] + result["mem"]:  # friendly names only for what's shown
            g["name"] = self._name(g["key"], first_pid.get(g["key"], 0), g["name"])
        return result

    def _end(self, key: str) -> dict:
        procs = [p for p in psutil.process_iter(["name"]) if (p.info.get("name") or "").lower() == key]
        if not procs:
            return {"left": 0, "denied": 0}
        # First, as Task Manager does for apps: ask their windows to close (apps may ask to save).
        asked = 0
        for w in win32.list_windows():
            if w["exe"] == key:
                try:
                    win32.close(w["id"])
                    asked += 1
                except OSError:
                    pass
        if asked:
            _, procs = psutil.wait_procs(procs, timeout=4)
        denied = 0
        for p in procs:
            try:
                p.terminate()  # on Windows: TerminateProcess
            except psutil.NoSuchProcess:
                pass
            except psutil.AccessDenied:
                denied += 1
        _, still = psutil.wait_procs(procs, timeout=3)
        return {"left": len(still), "denied": denied}

    @action
    async def end(self, args, client):
        key = args.get("key")
        latest = self.hub.last("processes") or {}
        group = next((g for g in (latest.get("cpu", []) + latest.get("mem", [])) if g["key"] == key), None)
        if not isinstance(key, str) or not group:
            raise ActionError("That app isn't in the list any more.")
        if group["protected"]:
            raise ActionError(f"{group['name']} is part of Windows (or PadDock), so it can't be ended here.")
        result = await asyncio.to_thread(self._end, key)
        self.log.info("%s ended %s: %s", client.device.name, key, result)
        if result.get("denied") and result.get("left"):
            raise ActionError(f"{group['name']} runs as administrator, so Windows doesn't let PadDock end it.")
        if result.get("left"):
            raise ActionError(f"{group['name']} is still running. Try again, or close it on the PC.")
        return True

    def router(self):
        r = APIRouter()

        @r.get("/icon/{key}")
        async def icon(key: str):
            path = self._paths.get(key.lower())  # only programs from the list: no arbitrary files
            if not path or not os.path.isfile(path):
                return Response(status_code=404)
            from ..icons import extract_png

            png = await asyncio.to_thread(extract_png, path, 0, 96)
            if not png:
                return Response(status_code=404)
            return Response(png, media_type="image/png", headers={"cache-control": "private, max-age=86400"})

        return r
