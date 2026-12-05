"""Windows desktop windows: which ones are open (the same ones Alt+Tab shows), and acting
on them: bring to front, minimise, maximise, snap to half the screen, close.

Windows only. The pure helpers at the top (which windows count, where a snapped window
goes, keeping the taskbar order stable) have no Windows calls and are tested on any OS.
The Win32 functions are loaded on first use.
"""
from __future__ import annotations

import ntpath
import os
import struct
import threading
from dataclasses import dataclass

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
WS_EX_NOACTIVATE = 0x08000000
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14
SW_MAXIMIZE, SW_MINIMIZE, SW_RESTORE = 3, 6, 9
SWP_NOZORDER, SWP_NOOWNERZORDER, SWP_NOACTIVATE = 0x0004, 0x0200, 0x0010
WM_CLOSE = 0x0010
MONITOR_DEFAULTTONEAREST = 2
KEYEVENTF_KEYUP = 0x0002
ERROR_ACCESS_DENIED = 5

# Shell surfaces that are top-level windows but never belong in a task switcher.
SKIP_CLASSES = {
    "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow",
    "ApplicationManager_DesktopShellWindow", "Windows.Internal.Shell.TabProxyWindow",
    "XamlExplorerHostIslandWindow", "TopLevelWindowForOverflowXamlIsland",
}
# Store (UWP) apps live inside a frame owned by this host; the real app is a child window.
FRAME_HOST = "applicationframehost.exe"


class AdminWindow(PermissionError):
    """The window belongs to a program running as administrator (Windows blocks us)."""


@dataclass
class RawWindow:
    hwnd: int
    title: str
    cls: str
    visible: bool
    owner: int
    exstyle: int
    cloaked: bool


# ---- pure helpers ---------------------------------------------------------------------
def is_switchable(w: RawWindow) -> bool:
    """The Alt+Tab rules, simplified: visible, not cloaked (other virtual desktops, hidden
    Store apps), titled, not a shell surface, and either a forced app window or an
    unowned window that isn't a tool window."""
    if not w.visible or w.cloaked or not w.title.strip() or w.cls in SKIP_CLASSES:
        return False
    if w.exstyle & WS_EX_APPWINDOW:
        return True
    if w.owner:
        return False
    return not w.exstyle & (WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)


def snap_rect(work: tuple[int, int, int, int], side: str, frame: tuple[int, int, int, int] = (0, 0, 0, 0)):
    """(x, y, w, h) that puts a window's visible edges on the left or right half of a
    monitor's work area (left, top, right, bottom). `frame` is the invisible resize border
    Windows adds around windows (left, top, right, bottom), which the window rect includes."""
    left, top, right, bottom = work
    mid = left + (right - left) // 2
    if side == "left":
        x0, x1 = left, mid
    elif side == "right":
        x0, x1 = mid, right
    else:
        raise ValueError(side)
    fl, ft, fr, fb = (max(0, v) for v in frame)
    return x0 - fl, top - ft, (x1 - x0) + fl + fr, (bottom - top) + ft + fb


def stable_order(previous: list[int], current: list[int]) -> list[int]:
    """Taskbar order: windows keep their place; new ones are added at the end."""
    now = set(current)
    kept = [h for h in previous if h in now]
    seen = set(kept)
    return kept + [h for h in current if h not in seen]


MAX_PINS = 30
# Pins whose target isn't a program file: the program their windows belong to.
PIN_APP_EXES = {"microsoft.windows.explorer": "explorer.exe"}


def pin_matches(pin: dict, win: dict) -> bool:
    """Does an open window belong to a pinned app? Both may carry an app id (installed web
    apps, Store apps, some programs); otherwise the program file decides. A browser's web
    app and the browser itself share a program but not an app id, so they stay apart."""
    p_id, w_id = (pin.get("app_id") or "").lower(), (win.get("app_id") or "").lower()
    if p_id and w_id:
        return p_id == w_id
    if w_id:  # the window is a web/Store app; a pin without an app id is its host program
        return False
    exe = (pin.get("exe") or "").lower()
    return bool(exe) and exe == (win.get("exe") or "").lower()


def taskbar_items(pins: list[dict], wins: list[dict]) -> list[dict]:
    """The bar's order: each pin in place (its open windows, or the closed pin itself),
    then the windows of unpinned apps."""
    used: set[int] = set()
    items: list[dict] = []
    for p in pins:
        mine = [w for w in wins if w["id"] not in used and pin_matches(p, w)]
        if mine:
            for w in mine:
                used.add(w["id"])
                items.append({**w, "pin": p["id"]})
        else:
            items.append({"pin": p["id"], "app": p.get("name") or "App", "key": f"pin:{p['id']}", "closed": True})
    items.extend(w for w in wins if w["id"] not in used)
    return items


def fallback_name(exe_path: str) -> str:
    # Always a Windows path (ntpath), so this also works in the tests on other systems.
    stem = ntpath.splitext(ntpath.basename(exe_path or ""))[0]
    return stem[:1].upper() + stem[1:] if stem else "App"


# ---- Win32 ------------------------------------------------------------------------------
_api = None
_api_lock = threading.Lock()
_names: dict[str, str] = {}


def _load():
    global _api
    with _api_lock:
        if _api is not None:
            return _api
        import ctypes
        from ctypes import wintypes as W

        u = ctypes.WinDLL("user32", use_last_error=True)
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        d = ctypes.WinDLL("dwmapi")
        v = ctypes.WinDLL("version")

        class RECT(ctypes.Structure):
            _fields_ = [("left", W.LONG), ("top", W.LONG), ("right", W.LONG), ("bottom", W.LONG)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", W.DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", W.DWORD)]

        def sig(fn, res, *args):
            fn.restype, fn.argtypes = res, list(args)
            return fn

        get_long = getattr(u, "GetWindowLongPtrW", None) or u.GetWindowLongW
        api = type("Api", (), {})()
        api.ct, api.W, api.RECT, api.MONITORINFO = ctypes, W, RECT, MONITORINFO
        api.ENUMPROC = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        api.EnumWindows = sig(u.EnumWindows, W.BOOL, api.ENUMPROC, W.LPARAM)
        api.EnumChildWindows = sig(u.EnumChildWindows, W.BOOL, W.HWND, api.ENUMPROC, W.LPARAM)
        # Not GetWindowText: for a window of our own process that sends it a message and waits,
        # forever if that window's thread isn't handling messages. This only reads the title.
        api.InternalGetWindowText = sig(u.InternalGetWindowText, ctypes.c_int, W.HWND, W.LPWSTR, ctypes.c_int)
        api.GetClassNameW = sig(u.GetClassNameW, ctypes.c_int, W.HWND, W.LPWSTR, ctypes.c_int)
        api.IsWindow = sig(u.IsWindow, W.BOOL, W.HWND)
        api.IsWindowVisible = sig(u.IsWindowVisible, W.BOOL, W.HWND)
        api.IsIconic = sig(u.IsIconic, W.BOOL, W.HWND)
        api.IsZoomed = sig(u.IsZoomed, W.BOOL, W.HWND)
        api.GetWindow = sig(u.GetWindow, W.HWND, W.HWND, W.UINT)
        api.GetWindowLong = sig(get_long, ctypes.c_ssize_t, W.HWND, ctypes.c_int)
        api.GetForegroundWindow = sig(u.GetForegroundWindow, W.HWND)
        api.SetForegroundWindow = sig(u.SetForegroundWindow, W.BOOL, W.HWND)
        api.BringWindowToTop = sig(u.BringWindowToTop, W.BOOL, W.HWND)
        api.ShowWindow = sig(u.ShowWindow, W.BOOL, W.HWND, ctypes.c_int)
        api.SetWindowPos = sig(u.SetWindowPos, W.BOOL, W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT)
        api.GetWindowRect = sig(u.GetWindowRect, W.BOOL, W.HWND, ctypes.POINTER(RECT))
        api.PostMessageW = sig(u.PostMessageW, W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
        api.GetWindowThreadProcessId = sig(u.GetWindowThreadProcessId, W.DWORD, W.HWND, ctypes.POINTER(W.DWORD))
        api.AttachThreadInput = sig(u.AttachThreadInput, W.BOOL, W.DWORD, W.DWORD, W.BOOL)
        api.keybd_event = sig(u.keybd_event, None, W.BYTE, W.BYTE, W.DWORD, ctypes.c_size_t)
        api.MonitorFromWindow = sig(u.MonitorFromWindow, W.HMONITOR, W.HWND, W.DWORD)
        api.GetMonitorInfoW = sig(u.GetMonitorInfoW, W.BOOL, W.HMONITOR, ctypes.POINTER(MONITORINFO))
        api.GetCurrentThreadId = sig(k.GetCurrentThreadId, W.DWORD)
        api.OpenProcess = sig(k.OpenProcess, W.HANDLE, W.DWORD, W.BOOL, W.DWORD)
        api.CloseHandle = sig(k.CloseHandle, W.BOOL, W.HANDLE)
        api.QueryFullProcessImageNameW = sig(k.QueryFullProcessImageNameW, W.BOOL, W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD))
        api.DwmGetWindowAttribute = sig(d.DwmGetWindowAttribute, ctypes.c_long, W.HWND, W.DWORD, ctypes.c_void_p, W.DWORD)
        api.GetFileVersionInfoSizeW = sig(v.GetFileVersionInfoSizeW, W.DWORD, W.LPCWSTR, ctypes.POINTER(W.DWORD))
        api.GetFileVersionInfoW = sig(v.GetFileVersionInfoW, W.BOOL, W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p)
        api.VerQueryValueW = sig(v.VerQueryValueW, W.BOOL, ctypes.c_void_p, W.LPCWSTR, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(W.UINT))
        _api = api
        return api


def _text(a, fn, hwnd, n=512) -> str:
    buf = a.ct.create_unicode_buffer(n)
    fn(hwnd, buf, n)
    return buf.value


def _raw(a, hwnd) -> RawWindow:
    cloaked = a.ct.c_int(0)
    a.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, a.ct.byref(cloaked), a.ct.sizeof(cloaked))
    return RawWindow(
        hwnd=hwnd, title=_text(a, a.InternalGetWindowText, hwnd, 512), cls=_text(a, a.GetClassNameW, hwnd, 256),
        visible=bool(a.IsWindowVisible(hwnd)), owner=a.GetWindow(hwnd, 4) or 0,  # GW_OWNER
        exstyle=a.GetWindowLong(hwnd, GWL_EXSTYLE) & 0xFFFFFFFF, cloaked=bool(cloaked.value))


def _pid(a, hwnd) -> int:
    pid = a.W.DWORD(0)
    a.GetWindowThreadProcessId(hwnd, a.ct.byref(pid))
    return pid.value


def _exe(a, pid: int) -> str:
    h = a.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        size = a.W.DWORD(1024)
        buf = a.ct.create_unicode_buffer(size.value)
        return buf.value if a.QueryFullProcessImageNameW(h, 0, buf, a.ct.byref(size)) else ""
    finally:
        a.CloseHandle(h)


def _store_app_exe(a, hwnd, host_pid: int) -> str:
    """The real program behind a Store app's frame: its child window from another process."""
    found: list[int] = []

    def cb(child, _):
        p = _pid(a, child)
        if p and p != host_pid:
            found.append(p)
            return False
        return True

    a.EnumChildWindows(hwnd, a.ENUMPROC(cb), 0)
    return _exe(a, found[0]) if found else ""


def display_name(path: str) -> str:
    """The program's own name (FileDescription), e.g. "Google Chrome"; cached."""
    if not path:
        return "App"
    if path in _names:
        return _names[path]
    name = ""
    try:
        a = _load()
        size = a.GetFileVersionInfoSizeW(path, None)
        if size:
            buf = a.ct.create_string_buffer(size)
            if a.GetFileVersionInfoW(path, 0, size, buf):
                ptr, n = a.ct.c_void_p(), a.W.UINT(0)
                langs = [(0x0409, 0x04B0)]
                if a.VerQueryValueW(buf, "\\VarFileInfo\\Translation", a.ct.byref(ptr), a.ct.byref(n)) and n.value >= 4:
                    langs.insert(0, struct.unpack("<HH", a.ct.string_at(ptr, 4)))
                for lang, cp in langs:
                    if a.VerQueryValueW(buf, f"\\StringFileInfo\\{lang:04x}{cp:04x}\\FileDescription", a.ct.byref(ptr), a.ct.byref(n)) and n.value:
                        name = a.ct.wstring_at(ptr, n.value).strip("\0 ").strip()
                        if name:
                            break
    except Exception:
        name = ""
    _names[path] = name = (name or fallback_name(path))[:60]
    return name


# ---- app identity (installed web apps, Store apps) ---------------------------------------
# A window can carry its own app ID (AppUserModelID), separate from its program's: an
# installed web app runs in firefox.exe or msedge.exe but is "YouTube" or "YouTube Music".
# The Windows taskbar looks that ID up in the Start menu's apps folder for the name and icon;
# so do we.
_com = threading.local()
_app_ids: dict[int, str] = {}  # hwnd -> app id ("" if none)
_app_names: dict[str, str | None] = {}  # app id -> name in the apps folder (None if not there)
FOLDERID_APPS = "1e87508d-89c2-42f0-8a7e-645a0f50ca58"
IID_PROPERTY_STORE = "886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"
IID_SHELL_ITEM = "43826d1e-e718-42ee-bc55-a1e261c37bfe"
IID_IMAGE_FACTORY = "bcc18b79-ba16-442f-80c4-8a59c30c463b"
PKEY_APP_ID = ("9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3", 5)


def _shell():
    """COM and shell32 bits for the app-id lookups, set up once per thread."""
    a = _load()
    if getattr(_com, "s", None):
        return _com.s
    import ctypes
    import uuid
    from ctypes import wintypes as W

    ole32 = ctypes.WinDLL("ole32")
    ole32.CoInitializeEx(None, 0)  # multithreaded, like the rest of PadDock; fine if already done

    class GUID(ctypes.Structure):
        _fields_ = [("d1", W.DWORD), ("d2", W.WORD), ("d3", W.WORD), ("d4", ctypes.c_ubyte * 8)]

    class PROPERTYKEY(ctypes.Structure):
        _fields_ = [("fmtid", GUID), ("pid", W.DWORD)]

    class PROPVARIANT(ctypes.Structure):
        _fields_ = [("vt", W.USHORT), ("r1", W.WORD), ("r2", W.WORD), ("r3", W.WORD), ("p", ctypes.c_void_p), ("p2", ctypes.c_void_p)]

    class SIZE(ctypes.Structure):
        _fields_ = [("cx", W.LONG), ("cy", W.LONG)]

    def guid(text):
        u = uuid.UUID(text)
        g = GUID(u.fields[0], u.fields[1], u.fields[2])
        g.d4[:] = list(u.bytes[8:])
        return g

    sh = ctypes.WinDLL("shell32")
    sh.SHGetPropertyStoreForWindow.argtypes = [W.HWND, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    sh.SHGetPropertyStoreForWindow.restype = ctypes.c_long
    sh.SHCreateItemInKnownFolder.argtypes = [ctypes.POINTER(GUID), W.DWORD, W.LPCWSTR, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    sh.SHCreateItemInKnownFolder.restype = ctypes.c_long
    ole32.PropVariantClear.argtypes = [ctypes.POINTER(PROPVARIANT)]
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]

    def method(obj, index, *argtypes):
        vtbl = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)(vtbl[index])

    s = type("Shell", (), {})()
    s.ct, s.W, s.sh, s.ole32, s.method = ctypes, W, sh, ole32, method
    s.PROPERTYKEY, s.PROPVARIANT, s.SIZE = PROPERTYKEY, PROPVARIANT, SIZE
    s.apps, s.iid_store, s.iid_item, s.iid_image = guid(FOLDERID_APPS), guid(IID_PROPERTY_STORE), guid(IID_SHELL_ITEM), guid(IID_IMAGE_FACTORY)
    s.pkey_app_id = PROPERTYKEY(guid(PKEY_APP_ID[0]), PKEY_APP_ID[1])
    _com.s = s
    return s


def window_app_id(hwnd: int) -> str:
    """The window's own AppUserModelID, or "" (most windows have none of their own)."""
    if hwnd in _app_ids:
        return _app_ids[hwnd]
    value = ""
    try:
        s = _shell()
        store = s.ct.c_void_p()
        if s.sh.SHGetPropertyStoreForWindow(hwnd, s.ct.byref(s.iid_store), s.ct.byref(store)) == 0 and store:
            try:
                pv = s.PROPVARIANT()
                get_value = s.method(store, 5, s.ct.POINTER(s.PROPERTYKEY), s.ct.POINTER(s.PROPVARIANT))
                if get_value(store, s.ct.byref(s.pkey_app_id), s.ct.byref(pv)) == 0 and pv.vt == 31 and pv.p:  # VT_LPWSTR
                    value = s.ct.wstring_at(pv.p)[:300]
                s.ole32.PropVariantClear(s.ct.byref(pv))
            finally:
                s.method(store, 2)(store)  # Release
    except Exception:
        value = ""
    if value:  # "none" isn't cached: a browser may set the id just after opening the window
        _app_ids[hwnd] = value
    return value


def _apps_folder_item(app_id: str, iid):
    s = _shell()
    obj = s.ct.c_void_p()
    if s.sh.SHCreateItemInKnownFolder(s.ct.byref(s.apps), 0, app_id, s.ct.byref(iid), s.ct.byref(obj)) == 0 and obj:
        return s, obj
    return s, None


def app_name(app_id: str) -> str | None:
    """The app's name in the Start menu's apps folder ("YouTube Music"), or None."""
    if not app_id:
        return None
    if app_id in _app_names:
        return _app_names[app_id]
    name = None
    try:
        s, item = _apps_folder_item(app_id, _shell().iid_item)
        if item:
            try:
                out = s.ct.c_void_p()
                if s.method(item, 5, s.W.DWORD, s.ct.POINTER(s.ct.c_void_p))(item, 0, s.ct.byref(out)) == 0 and out:  # GetDisplayName
                    name = s.ct.wstring_at(out).strip()[:80] or None
                    s.ole32.CoTaskMemFree(out)
            finally:
                s.method(item, 2)(item)
    except Exception:
        name = None
    _app_names[app_id] = name
    return name


def app_icon_png(app_id: str, size: int = 128) -> bytes | None:
    """The app's icon from the apps folder, as the taskbar shows it, or None."""
    try:
        s, factory = _apps_folder_item(app_id, _shell().iid_image)
        if not factory:
            return None
        try:
            hbm = s.W.HBITMAP()
            get_image = s.method(factory, 3, s.SIZE, s.W.UINT, s.ct.POINTER(s.W.HBITMAP))
            if get_image(factory, s.SIZE(size, size), 0x4 | 0x1, s.ct.byref(hbm)) != 0 or not hbm:  # ICONONLY | BIGGERSIZEOK
                return None
        finally:
            s.method(factory, 2)(factory)
        import io

        from . import winicons

        hdc = winicons.user32.GetDC(None)
        try:
            bmp = winicons.BITMAP()
            if not winicons.gdi32.GetObjectW(hbm, s.ct.sizeof(bmp), s.ct.byref(bmp)):
                return None
            w, h = bmp.bmWidth, abs(bmp.bmHeight)
            hdr = winicons.BITMAPINFOHEADER(biSize=s.ct.sizeof(winicons.BITMAPINFOHEADER), biWidth=w, biHeight=-h, biPlanes=1, biBitCount=32)
            buf = s.ct.create_string_buffer(w * h * 4)
            if not winicons.gdi32.GetDIBits(hdc, hbm, 0, h, buf, s.ct.byref(hdr), 0):
                return None
        finally:
            winicons.user32.ReleaseDC(None, hdc)
            winicons.gdi32.DeleteObject(hbm)
        from PIL import Image

        img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRa", 0, 1)  # shell images use premultiplied alpha
        if img.getchannel("A").getbbox() is None:
            return None
        out = io.BytesIO()
        img.save(out, "PNG")
        return out.getvalue()
    except Exception:
        return None


PKEY_LINK_TARGET = ("b9b4b3fc-2b51-4a42-b5d8-324146afcf25", 2)
TASKBAR_PINS_DIR = r"%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar"


def shortcut_info(lnk_path: str) -> dict:
    """A .lnk's app id and target, read the way the shell does (no shortcut is run)."""
    import uuid

    s = _shell()
    if not hasattr(s, "pkey_target"):
        u = uuid.UUID(PKEY_LINK_TARGET[0])
        g = type(s.apps)(u.fields[0], u.fields[1], u.fields[2])
        g.d4[:] = list(u.bytes[8:])
        s.pkey_target = s.PROPERTYKEY(g, PKEY_LINK_TARGET[1])
        s.sh.SHGetPropertyStoreFromParsingName.argtypes = [s.W.LPCWSTR, s.ct.c_void_p, s.ct.c_int, s.ct.POINTER(type(s.apps)), s.ct.POINTER(s.ct.c_void_p)]
        s.sh.SHGetPropertyStoreFromParsingName.restype = s.ct.c_long
    out = {"app_id": "", "target": ""}
    store = s.ct.c_void_p()
    if s.sh.SHGetPropertyStoreFromParsingName(lnk_path, None, 0, s.ct.byref(s.iid_store), s.ct.byref(store)) != 0 or not store:
        return out
    try:
        get_value = s.method(store, 5, s.ct.POINTER(s.PROPERTYKEY), s.ct.POINTER(s.PROPVARIANT))
        for name, key in (("app_id", s.pkey_app_id), ("target", s.pkey_target)):
            pv = s.PROPVARIANT()
            if get_value(store, s.ct.byref(key), s.ct.byref(pv)) == 0 and pv.vt == 31 and pv.p:
                out[name] = s.ct.wstring_at(pv.p)[:500]
            s.ole32.PropVariantClear(s.ct.byref(pv))
    finally:
        s.method(store, 2)(store)
    return out


def windows_taskbar_pins() -> list[dict]:
    """The apps pinned to the Windows taskbar, as PadDock pins (without ids)."""
    folder = os.path.expandvars(TASKBAR_PINS_DIR)
    pins = []
    try:
        names = sorted(n for n in os.listdir(folder) if n.lower().endswith(".lnk"))
    except OSError:
        return []
    for n in names:
        path = os.path.join(folder, n)
        info = shortcut_info(path)
        target, app_id = info["target"], info["app_id"]
        exe = os.path.basename(target).lower() if target.lower().endswith(".exe") else PIN_APP_EXES.get(app_id.lower(), "")
        if exe == "paddock.exe":
            continue
        pins.append({"name": os.path.splitext(n)[0][:60], "app_id": app_id, "exe": exe,
                     "path": target if target.lower().endswith(".exe") else "", "lnk": path})
    return pins


def launch_pin(pin: dict) -> None:
    """Open a pinned app the way Windows would: its taskbar shortcut, its app id in the
    Start menu's apps folder, or its program."""
    from .modules.launcher import shell_execute

    lnk, app_id, path = pin.get("lnk") or "", pin.get("app_id") or "", pin.get("path") or ""
    if lnk and os.path.isfile(lnk):
        shell_execute(lnk)
    elif app_id and app_name(app_id):
        shell_execute(f"shell:AppsFolder\\{app_id}")
    elif path and os.path.isfile(path):
        shell_execute(path, "", os.path.dirname(path))
    else:
        raise FileNotFoundError("This app isn't installed any more.")


def _describe(a, raw: RawWindow, front) -> dict:
    pid = _pid(a, raw.hwnd)
    path = _exe(a, pid)
    if os.path.basename(path).lower() == FRAME_HOST:
        path = _store_app_exe(a, raw.hwnd, pid) or path
    exe = os.path.basename(path).lower()
    app = raw.title if exe == FRAME_HOST or not path else display_name(path)
    app_id = window_app_id(raw.hwnd)
    own = app_name(app_id) if app_id else None
    return {"id": int(raw.hwnd), "title": raw.title[:200], "app": own or app, "exe": exe or "unknown",
            # One icon per app: installed web apps are told apart from their browser.
            "key": f"app:{app_id}" if own else f"exe:{exe or 'unknown'}",
            "min": bool(a.IsIconic(raw.hwnd)), "max": bool(a.IsZoomed(raw.hwnd)), "front": raw.hwnd == front,
            "path": path, "app_id": app_id if own else ""}


def list_windows() -> list[dict]:
    """Open app windows, front-most first. Each has a "path" (the program file), which the
    server keeps to itself for icons; strip it before sending to a device."""
    a = _load()
    hwnds: list[int] = []

    def cb(hwnd, _):
        hwnds.append(hwnd)
        return True

    a.EnumWindows(a.ENUMPROC(cb), 0)
    for gone in set(_app_ids) - set(hwnds):
        _app_ids.pop(gone, None)
    front = a.GetForegroundWindow()
    me = os.getpid()
    out = []
    for hwnd in hwnds:
        try:
            if _pid(a, hwnd) == me:
                continue  # PadDock's own (hidden) windows, such as a file picker's
            raw = _raw(a, hwnd)
            if is_switchable(raw):
                out.append(_describe(a, raw, front))
        except OSError:
            continue  # the window closed while we looked at it
    return out


def window_info(hwnd: int) -> dict | None:
    """The window if it is still an open app window, else None (so a device can only act
    on windows the switcher lists: never the taskbar, the desktop or hidden windows)."""
    a = _load()
    if not isinstance(hwnd, int) or hwnd <= 0 or not a.IsWindow(hwnd) or _pid(a, hwnd) == os.getpid():
        return None
    raw = _raw(a, hwnd)
    return _describe(a, raw, a.GetForegroundWindow()) if is_switchable(raw) else None


def _denied(a) -> bool:
    return a.ct.get_last_error() == ERROR_ACCESS_DENIED


def focus(hwnd: int) -> bool:
    """Bring a window to the front. Windows only lets the program that received the last
    input do that, so first send a harmless no-op key event (the usual technique), and if
    that isn't enough, briefly share input with the current front window."""
    a = _load()
    if a.IsIconic(hwnd):
        a.ShowWindow(hwnd, SW_RESTORE)
    if a.GetForegroundWindow() == hwnd:
        return True
    a.keybd_event(0, 0, 0, 0)
    a.keybd_event(0, 0, KEYEVENTF_KEYUP, 0)
    if a.SetForegroundWindow(hwnd) and a.GetForegroundWindow() == hwnd:
        return True
    fg = a.GetForegroundWindow()
    me, them = a.GetCurrentThreadId(), a.GetWindowThreadProcessId(fg, None) if fg else 0
    attached = bool(them and them != me and a.AttachThreadInput(me, them, True))
    try:
        a.BringWindowToTop(hwnd)
        a.SetForegroundWindow(hwnd)
    finally:
        if attached:
            a.AttachThreadInput(me, them, False)
    return a.GetForegroundWindow() == hwnd


def minimize(hwnd: int) -> None:
    _load().ShowWindow(hwnd, SW_MINIMIZE)


def toggle_maximize(hwnd: int) -> bool:
    """Maximise, or restore if already maximised. Returns True if now maximised."""
    a = _load()
    if a.IsZoomed(hwnd):
        a.ShowWindow(hwnd, SW_RESTORE)
        focus(hwnd)
        return False
    a.ShowWindow(hwnd, SW_MAXIMIZE)
    focus(hwnd)
    return True


def snap(hwnd: int, side: str) -> None:
    """Put a window on the left or right half of the monitor it is on (taskbar kept free)."""
    a = _load()
    if a.IsIconic(hwnd) or a.IsZoomed(hwnd):
        a.ShowWindow(hwnd, SW_RESTORE)
    mi = a.MONITORINFO()
    mi.cbSize = a.ct.sizeof(mi)
    if not a.GetMonitorInfoW(a.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST), a.ct.byref(mi)):
        raise OSError("No monitor for this window.")
    w = mi.rcWork
    work = (w.left, w.top, w.right, w.bottom)

    def visible():
        """(window rect, visible frame) or None if the frame can't be read."""
        wr, ef = a.RECT(), a.RECT()
        if a.GetWindowRect(hwnd, a.ct.byref(wr)) and a.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, a.ct.byref(ef), a.ct.sizeof(ef)) == 0:
            return (wr.left, wr.top, wr.right, wr.bottom), (ef.left, ef.top, ef.right, ef.bottom)
        return None

    def place(x, y, cx, cy):
        if not a.SetWindowPos(hwnd, None, x, y, cx, cy, SWP_NOZORDER | SWP_NOOWNERZORDER):
            if _denied(a):
                raise AdminWindow()
            raise OSError("Windows didn't move the window.")

    now = visible()
    frame = (now[1][0] - now[0][0], now[1][1] - now[0][1], now[0][2] - now[1][2], now[0][3] - now[1][3]) if now else (0, 0, 0, 0)
    x, y, cx, cy = snap_rect(work, side, frame)
    place(x, y, cx, cy)
    # Windows sometimes trims a pixel (DPI rounding, or a window against the screen edge):
    # compare the visible edges with where they should be and nudge once.
    target = snap_rect(work, side)
    after = visible()
    if after:
        (vl, vt, vr, vb) = after[1]
        tl, tt, tr, tb = target[0], target[1], target[0] + target[2], target[1] + target[3]
        dl, dt, dr, db = vl - tl, vt - tt, tr - vr, tb - vb
        if any((dl, dt, dr, db)) and max(abs(v) for v in (dl, dt, dr, db)) <= 16:
            place(x - dl, y - dt, cx + dl + dr, cy + dt + db)
    focus(hwnd)


def close(hwnd: int) -> None:
    """Ask the window to close, as its own close button would (it may ask to save)."""
    a = _load()
    if not a.PostMessageW(hwnd, WM_CLOSE, 0, 0):
        if _denied(a):
            raise AdminWindow()
        raise OSError("Windows didn't accept the close request.")


# ---- processes ------------------------------------------------------------------------
_ntq = None


def process_snapshot() -> list[tuple[int, str, int, int]]:
    """Every process in one system call, like Task Manager: (pid, program name, CPU time in
    100 ns units, private working set in bytes). Asking per process is ~100x slower."""
    global _ntq
    import ctypes
    from ctypes import wintypes as W

    class UNICODE_STRING(ctypes.Structure):
        _fields_ = [("Length", W.USHORT), ("MaximumLength", W.USHORT), ("Buffer", ctypes.c_void_p)]

    class SPI(ctypes.Structure):  # SYSTEM_PROCESS_INFORMATION (the start of it)
        _fields_ = [("NextEntryOffset", W.ULONG), ("NumberOfThreads", W.ULONG), ("WorkingSetPrivateSize", ctypes.c_longlong),
                    ("HardFaultCount", W.ULONG), ("NumberOfThreadsHighWatermark", W.ULONG), ("CycleTime", ctypes.c_ulonglong),
                    ("CreateTime", ctypes.c_longlong), ("UserTime", ctypes.c_longlong), ("KernelTime", ctypes.c_longlong),
                    ("ImageName", UNICODE_STRING), ("BasePriority", W.LONG), ("UniqueProcessId", ctypes.c_void_p)]

    if _ntq is None:
        f = ctypes.WinDLL("ntdll").NtQuerySystemInformation
        f.argtypes = [W.ULONG, ctypes.c_void_p, W.ULONG, ctypes.POINTER(W.ULONG)]
        f.restype = ctypes.c_long
        _ntq = f
    size = 1 << 20
    for _ in range(6):
        buf = ctypes.create_string_buffer(size)
        need = W.ULONG(0)
        status = _ntq(5, buf, size, ctypes.byref(need))  # SystemProcessInformation
        if status & 0xFFFFFFFF == 0xC0000004:  # STATUS_INFO_LENGTH_MISMATCH: grow and retry
            size = max(size * 2, need.value + 65536)
            continue
        if status != 0:
            raise OSError(f"NtQuerySystemInformation failed ({status & 0xFFFFFFFF:#x})")
        break
    else:
        raise OSError("Process list kept growing")
    out, offset, base = [], 0, ctypes.addressof(buf)
    while True:
        spi = SPI.from_address(base + offset)
        pid = spi.UniqueProcessId or 0
        name = ctypes.wstring_at(spi.ImageName.Buffer, spi.ImageName.Length // 2) if spi.ImageName.Buffer else ("System Idle Process" if pid == 0 else "")
        out.append((int(pid), name, spi.UserTime + spi.KernelTime, max(0, spi.WorkingSetPrivateSize)))
        if not spi.NextEntryOffset:
            break
        offset += spi.NextEntryOffset
    return out


def process_path(pid: int) -> str:
    """A process's program file ("" if Windows won't say, e.g. for protected processes)."""
    return _exe(_load(), pid)


def set_dpi_aware() -> None:
    """Use real pixels (per-monitor DPI awareness), so window positions are exact on scaled
    displays. Call once at startup, before any window is created."""
    try:
        import ctypes

        if not ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
