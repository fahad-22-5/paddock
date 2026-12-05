"""First-run setup: the device setup page and pairing progress. Runs on any OS.

    python tests/test_setup.py
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

HOME = Path(tempfile.mkdtemp(prefix="paddock-setuptest-"))
os.environ["PADDOCK_HOME"] = str(HOME)  # before importing server.paths
(HOME / "data").mkdir(exist_ok=True)
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from server import security  # noqa: E402
from server.security import CLOSED_MESSAGE, DeviceStore, Pairing  # noqa: E402
from server.setup_page import pairing_page, setup_page  # noqa: E402

STATE = {"app_url": "https://paddock.local:8765/", "app_url_ip": "https://192.168.1.8:8765/", "local_name": "paddock.local",
         "setup_url": "http://192.168.1.8:8766/", "https": True, "host": "DESK<b>&", "code": "123456"}


def _data(page: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', page, re.S).group(1))


def test_setup_page_with_https_walks_through_trust_then_home_screen():
    page = setup_page(STATE, version="1.0", on_pc=False, qr="")
    assert 'id="s-trust"' in page and 'href="/paddock-ca.crt"' in page
    assert re.search(r'id="s-install" hidden', page)  # step 2 waits for the trust check
    assert page.count('<li data-step=') == 3
    assert "DESK&lt;b&gt;&amp;" in page and "DESK<b>" not in page  # the PC name is escaped
    assert "This page is for your tablet" not in page
    assert "{{" not in page  # every placeholder filled
    assert _data(page) == {"https": True, "ipUrl": STATE["app_url_ip"], "nameUrl": STATE["app_url"], "onPc": False}


def test_setup_page_without_https_skips_the_certificate():
    page = setup_page({**STATE, "https": False}, version="1.0", on_pc=False, qr="")
    assert 'id="s-trust"' not in page and "/paddock-ca.crt" not in page
    assert 'id="s-install">' in page  # shown straight away
    assert page.count('<li data-step=') == 2 and "HTTPS is turned off" in page
    assert "{{" not in page


def test_setup_page_on_the_pc_says_it_is_for_the_device():
    page = setup_page(STATE, version="1.0", on_pc=True, qr="<svg>QR</svg>")
    assert "This page is for your tablet or phone" in page and "<svg>QR</svg>" in page
    assert _data(page)["onPc"] is True


def test_script_data_cannot_close_the_script():
    page = setup_page({**STATE, "app_url": "https://x/</script><script>alert(1)//"}, version="1.0", on_pc=False, qr="")
    assert "</script><script>alert(1)" not in page


def test_pairing_page_shows_the_code_only_while_open():
    page = pairing_page(STATE, qr="<svg/>", pairing={"open": True, "left": 95})
    assert "123 456" in page and "1:35" in page and "DESK&lt;b&gt;&amp;" in page and "{{" not in page
    closed = pairing_page(STATE, qr="<svg/>", pairing={"open": False, "locked": False})
    assert "123 456" not in closed and "Pairing is closed" in closed and "/local/pairing?open=1" in closed
    locked = pairing_page(STATE, qr="<svg/>", pairing={"open": False, "locked": True})
    assert "too many wrong codes" in locked and "{{" not in locked
    assert 'content="5;url=/local/pairing"' in page  # refreshing doesn't reopen pairing


def _fresh_store() -> DeviceStore:
    store = DeviceStore()
    store.revoke_all()
    return store


def test_first_run_is_open_and_pairing_closes_it():
    pairing = Pairing(_fresh_store())  # nothing paired yet: open for the first device
    assert pairing.is_open and pairing.status()["left"] > 500
    token, err = pairing.attempt("192.168.1.20", pairing.code, "iPad")
    assert token and not err
    assert not pairing.is_open  # one device per opening
    token, err = pairing.attempt("192.168.1.21", pairing.code, "Phone")
    assert token is None and err == CLOSED_MESSAGE  # the right code, but closed


def test_with_devices_pairing_starts_closed_and_opens_for_two_minutes():
    store = _fresh_store()
    store.add("Old iPad")
    pairing = Pairing(store)
    assert not pairing.is_open
    before = pairing.code
    assert pairing.attempt("192.168.1.20", before, "New")[1] == CLOSED_MESSAGE
    assert pairing.open()
    assert pairing.is_open and pairing.code != before  # opening makes a fresh code
    assert 100 < pairing.status()["left"] <= security.PAIRING_WINDOW
    code = pairing.code
    pairing.open()
    assert pairing.code == code  # opening again while open keeps the code
    pairing.open_until = time.time() - 1  # two minutes later
    assert not pairing.is_open and pairing.attempt("192.168.1.20", code, "New")[1] == CLOSED_MESSAGE
    pairing.open()
    pairing.close()
    assert not pairing.is_open


def test_wrong_codes_from_everywhere_lock_pairing_until_reopened_on_the_pc():
    store = _fresh_store()
    store.add("Old iPad")
    pairing = Pairing(store)
    pairing.open()
    # Spread over many addresses, so the per-address limit never kicks in.
    for i in range(security.MAX_FAILS_ALL):
        token, err = pairing.attempt(f"192.168.1.{100 + i}", "000000" if pairing.code != "000000" else "000001", "X")
        assert token is None
    assert pairing.is_locked and not pairing.is_open
    assert "locked" in pairing.attempt("192.168.1.99", pairing.code, "X")[1]  # even the right code
    assert pairing.open(unlock=False) is False and pairing.is_locked  # the first-run card can't unlock it
    assert pairing.open() and not pairing.is_locked and pairing.is_open  # Pair a device on the PC does
    token, err = pairing.attempt("192.168.1.99", pairing.code, "New iPad")
    assert token and not err


def test_the_code_changes_after_too_many_wrong_guesses():
    store = _fresh_store()
    store.add("Old iPad")
    pairing = Pairing(store)
    pairing.open()
    first = pairing.code
    wrong = "000000" if first != "000000" else "000001"
    for i in range(security.MAX_FAILS_PER_CODE):
        pairing.attempt(f"10.0.0.{i}", wrong, "X")
    assert pairing.code != first and pairing.is_open and not pairing.is_locked


def test_progress_is_recorded_and_pairing_marks_the_device():
    pairing = Pairing(_fresh_store())
    assert pairing.progress["seen"] == 0 and pairing.progress["paired"] == 0
    pairing.note("seen")
    pairing.note("trusted")
    pairing.note("anything else")  # ignored
    assert pairing.progress["seen"] > 0 and pairing.progress["trusted"] > 0 and "anything else" not in pairing.progress
    token, err = pairing.attempt("192.168.1.20", pairing.code, "iPad")
    assert token and not err
    assert pairing.progress["paired"] > 0 and pairing.progress["paired_name"] == "iPad"
    # The same name again: refused, and the code stays valid for another name.
    pairing.open()
    token, err = pairing.attempt("192.168.1.21", pairing.code, "iPad")
    assert token is None and "already paired" in err
    assert pairing.devices.suggest_name("iPad") == "iPad 2"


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
