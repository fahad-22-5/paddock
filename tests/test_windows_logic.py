"""The taskbar's decisions, without Windows: which windows count as open apps, where a
snapped window goes, and keeping the taskbar order stable. Runs on any OS.

    python tests/test_windows_logic.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from server.win32 import (  # noqa: E402
    WS_EX_APPWINDOW, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, RawWindow, fallback_name, is_switchable, pin_matches, snap_rect,
    stable_order, taskbar_items,
)


def win(**kw):
    base = dict(hwnd=1, title="Document - Notepad", cls="Notepad", visible=True, owner=0, exstyle=0, cloaked=False)
    return RawWindow(**{**base, **kw})


def test_normal_app_window_counts():
    assert is_switchable(win())


def test_hidden_untitled_cloaked_windows_dont():
    assert not is_switchable(win(visible=False))
    assert not is_switchable(win(title="   "))
    assert not is_switchable(win(cloaked=True))  # another virtual desktop, or a suspended Store app


def test_shell_surfaces_dont():
    for cls in ("Shell_TrayWnd", "Progman", "WorkerW", "Windows.UI.Core.CoreWindow"):
        assert not is_switchable(win(cls=cls, title="Taskbar")), cls


def test_owned_and_tool_windows_dont_unless_forced():
    assert not is_switchable(win(owner=42))  # a dialog belonging to another window
    assert not is_switchable(win(exstyle=WS_EX_TOOLWINDOW))  # floating palettes
    assert not is_switchable(win(exstyle=WS_EX_NOACTIVATE))
    assert is_switchable(win(owner=42, exstyle=WS_EX_APPWINDOW))  # the app asked to be on the taskbar


def test_snap_halves_of_the_work_area():
    work = (0, 0, 1920, 1032)  # taskbar takes the bottom 48 px
    assert snap_rect(work, "left") == (0, 0, 960, 1032)
    assert snap_rect(work, "right") == (960, 0, 960, 1032)


def test_snap_includes_invisible_borders():
    # Windows 10/11 windows have ~7 px invisible resize borders left, right and bottom.
    x, y, w, h = snap_rect((0, 0, 1920, 1032), "left", (7, 0, 7, 7))
    assert (x, y, w, h) == (-7, 0, 974, 1039)
    assert x + 7 == 0 and x + w - 7 == 960 and y + h - 7 == 1032  # the visible edges line up


def test_snap_on_second_monitor_and_bad_side():
    assert snap_rect((1920, 0, 3840, 1080), "right") == (2880, 0, 960, 1080)
    try:
        snap_rect((0, 0, 100, 100), "up")
    except ValueError:
        return
    raise AssertionError("bad side accepted")


def test_taskbar_order_is_stable():
    order = stable_order([], [30, 20, 10])  # first look: front-most first
    assert order == [30, 20, 10]
    order = stable_order(order, [10, 30, 20])  # focus changed: nothing moves
    assert order == [30, 20, 10]
    order = stable_order(order, [40, 10, 30])  # 20 closed, 40 opened: added at the end
    assert order == [30, 10, 40]


def test_fallback_names():
    assert fallback_name(r"C:\Program Files\Foo\foobar.exe") == "Foobar"
    assert fallback_name("") == "App"


# ---- pins ---------------------------------------------------------------------------
FIREFOX = {"id": 1, "exe": "firefox.exe", "app_id": "308046B0AF4A39CB", "app": "Firefox"}
YOUTUBE = {"id": 2, "exe": "firefox.exe", "app_id": "6f6da249-112b", "app": "YouTube"}
CODE = {"id": 3, "exe": "code.exe", "app_id": "", "app": "Visual Studio Code"}
EXPLORER = {"id": 4, "exe": "explorer.exe", "app_id": "", "app": "File Explorer"}
CLAUDE = {"id": 5, "exe": "claude.exe", "app_id": "", "app": "Claude"}


def test_pins_match_by_app_id_then_program():
    assert pin_matches({"app_id": "308046B0AF4A39CB", "exe": "firefox.exe"}, FIREFOX)
    assert not pin_matches({"app_id": "308046B0AF4A39CB", "exe": "firefox.exe"}, YOUTUBE)  # same program, other app
    assert pin_matches({"app_id": "6F6DA249-112B", "exe": "firefox.exe"}, YOUTUBE)  # ids ignore case
    assert not pin_matches({"app_id": "", "exe": "firefox.exe"}, YOUTUBE)  # a web app isn't its browser
    # VS Code's pin has an app id but its windows don't: the program decides
    assert pin_matches({"app_id": "Microsoft.VisualStudioCode", "exe": "code.exe"}, CODE)
    assert pin_matches({"app_id": "Microsoft.Windows.Explorer", "exe": "explorer.exe"}, EXPLORER)
    assert not pin_matches({"app_id": "", "exe": ""}, CLAUDE)


def test_bar_order_pins_first_then_others():
    pins = [{"id": "p1", "name": "YouTube", "app_id": "6f6da249-112b", "exe": "firefox.exe"},
            {"id": "p2", "name": "Spotify", "app_id": "", "exe": "spotify.exe"},
            {"id": "p3", "name": "Code", "app_id": "Microsoft.VisualStudioCode", "exe": "code.exe"}]
    code2 = {**CODE, "id": 6}
    items = taskbar_items(pins, [CLAUDE, FIREFOX, YOUTUBE, CODE, code2])
    shown = [(i.get("id"), i.get("pin"), bool(i.get("closed"))) for i in items]
    assert shown == [
        (2, "p1", False),        # YouTube's window sits in its pin's place
        (None, "p2", True),      # Spotify is pinned but closed
        (3, "p3", False), (6, "p3", False),  # both Code windows in Code's place
        (5, None, False), (1, None, False),  # then unpinned apps, in their taskbar order
    ], shown
    assert items[1]["key"] == "pin:p2" and items[1]["app"] == "Spotify"


# ---- top processes ----------------------------------------------------------------
def test_processes_group_like_task_manager():
    from server.modules.processes import group_processes, top

    rows = [{"exe": "chrome.exe", "name": "chrome.exe", "cpu": 5.0, "mem": 300},
            {"exe": "chrome.exe", "name": "chrome.exe", "cpu": 2.5, "mem": 200},
            {"exe": "svchost.exe", "name": "svchost.exe", "cpu": 1.0, "mem": 50},
            {"exe": "python.exe", "name": "python.exe", "cpu": 9.0, "mem": 10},
            {"exe": "paddock.exe", "name": "PadDock.exe", "cpu": 0.5, "mem": 90},
            {"exe": "system idle process", "name": "System Idle Process", "cpu": 80.0, "mem": 0}]
    groups = {g["key"]: g for g in group_processes(rows, own_exe="python.exe")}
    assert "system idle process" not in groups
    assert groups["chrome.exe"]["count"] == 2 and groups["chrome.exe"]["cpu"] == 7.5 and groups["chrome.exe"]["mem"] == 500
    assert groups["svchost.exe"]["protected"] and groups["paddock.exe"]["protected"]
    assert groups["python.exe"]["protected"]  # PadDock's own process when run from source
    assert not groups["chrome.exe"]["protected"]
    assert [g["key"] for g in top(list(groups.values()), "mem", 2)] == ["chrome.exe", "paddock.exe"]


def test_listing_windows_survives_a_window_that_never_answers():
    """A hidden window of our own whose thread stopped handling messages (as Tk left behind
    after a file picker) used to hang the window list, and with it the dock's taskbar."""
    if sys.platform != "win32":
        return
    import ctypes
    import threading
    from ctypes import wintypes as W

    from server import win32

    u = ctypes.WinDLL("user32")
    u.CreateWindowExW.restype = W.HWND
    u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
    u.DestroyWindow.argtypes = [W.HWND]
    made, release = threading.Event(), threading.Event()

    def stuck():
        hwnd = u.CreateWindowExW(0, "STATIC", "PadDock hang test", 0, 0, 0, 10, 10, None, None, None, None)  # hidden
        made.set()
        release.wait(60)  # holds the window but never handles a message
        u.DestroyWindow(hwnd)

    threading.Thread(target=stuck, daemon=True).start()
    assert made.wait(5)
    out, done = {}, threading.Event()

    def lister():
        out["wins"] = win32.list_windows()
        out["one"] = win32.window_info(out["wins"][0]["id"]) if out["wins"] else None
        done.set()

    threading.Thread(target=lister, daemon=True).start()
    finished = done.wait(10)
    release.set()
    assert finished, "listing windows hung on a window that doesn't answer"
    assert not any(w["title"] == "PadDock hang test" for w in out["wins"])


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
