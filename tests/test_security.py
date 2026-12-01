"""Security rules that must not regress. Runs on any OS.

    python tests/test_security.py
"""
from __future__ import annotations

import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HOME = Path(tempfile.mkdtemp(prefix="paddock-sectest-"))
os.environ["PADDOCK_HOME"] = str(HOME)  # before importing server.paths
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cryptography import x509  # noqa: E402
from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402
from cryptography.x509.oid import NameOID  # noqa: E402
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError  # noqa: E402

from server import certs  # noqa: E402
from server.modules.base import ActionError  # noqa: E402


def _fresh():
    certs.replace_ca()
    certs.CERT_DIR.mkdir(parents=True, exist_ok=True)


def _load(path):
    return x509.load_pem_x509_certificates(path.read_bytes())


def _verify(leaf, ca, name):
    v = PolicyBuilder().store(Store([ca])).time(dt.datetime.now(dt.timezone.utc)).build_server_verifier(name)
    v.verify(leaf, [])


# ---- certificate authority ------------------------------------------------------------
def test_new_ca_is_limited_to_local_names():
    _fresh()
    certs.ensure_certs(["192.168.1.9"], ["paddock.local"])
    ca = _load(certs.CA_CERT)[0]
    assert certs.has_name_constraints(ca)
    assert not certs.legacy_ca()
    leaf = _load(certs.SERVER_CERT)[0]
    _verify(leaf, ca, x509.DNSName("paddock.local"))  # what the device opens
    import ipaddress

    _verify(leaf, ca, x509.IPAddress(ipaddress.ip_address("192.168.1.9")))


def test_stolen_ca_key_cant_impersonate_websites():
    _fresh()
    certs.ensure_certs(["192.168.1.9"], ["paddock.local"])
    ca = _load(certs.CA_CERT)[0]
    from cryptography.hazmat.primitives import serialization

    ca_key = serialization.load_pem_private_key(certs.CA_KEY.read_bytes(), None)
    key = ec.generate_private_key(ec.SECP256R1())
    now = dt.datetime.now(dt.timezone.utc)
    evil = (x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "www.bank.example")]))
            .issuer_name(ca.subject).public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - dt.timedelta(days=1)).not_valid_after(now + dt.timedelta(days=30))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("www.bank.example")]), critical=False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
            .sign(ca_key, hashes.SHA256()))
    try:
        _verify(evil, ca, x509.DNSName("www.bank.example"))
    except VerificationError:
        return
    raise AssertionError("a certificate for a public website was accepted")


def test_leaf_leaves_out_names_outside_the_limits():
    _fresh()
    certs.ensure_certs(["192.168.1.9", "8.8.8.8"], ["paddock.local", "example.com"])
    leaf = _load(certs.SERVER_CERT)[0]
    san = leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    names = san.get_values_for_type(x509.DNSName)
    ips = [str(i) for i in san.get_values_for_type(x509.IPAddress)]
    assert "paddock.local" in names and "localhost" in names
    assert "example.com" not in names and "8.8.8.8" not in ips
    assert all(certs.name_allowed(n) for n in names)  # e.g. no bare PC name
    # and it is not reissued on every start
    before = certs.SERVER_CERT.read_bytes()
    certs.ensure_certs(["192.168.1.9", "8.8.8.8"], ["paddock.local", "example.com"])
    assert certs.SERVER_CERT.read_bytes() == before


def test_old_ca_is_detected_and_replaced():
    _fresh()
    # An old-style CA: same as before, but without name constraints.
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "PadDock Local CA (old)")])
    now = dt.datetime.now(dt.timezone.utc)
    old = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
           .serial_number(x509.random_serial_number()).not_valid_before(now).not_valid_after(now + dt.timedelta(days=9))
           .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True).sign(key, hashes.SHA256()))
    certs._write_key(certs.CA_KEY, key)
    from cryptography.hazmat.primitives import serialization

    certs.CA_CERT.write_bytes(old.public_bytes(serialization.Encoding.PEM))
    certs.ensure_certs(["192.168.1.9"], ["paddock.local"])  # an old CA keeps working until replaced
    assert certs.legacy_ca()
    certs.replace_ca()
    assert not certs.CA_KEY.exists() and not certs.CA_CERT.exists()
    certs.ensure_certs(["192.168.1.9"], ["paddock.local"])
    assert not certs.legacy_ca()
    assert _load(certs.CA_CERT)[0].subject != name


# ---- devices ------------------------------------------------------------------------
class _Dev:
    def __init__(self, i):
        self.id = i


class _Client:
    def __init__(self, i):
        self.device = _Dev(i)


class _Devices:
    def __init__(self):
        self.ids = {"aaa", "bbb"}

    def revoke(self, i):
        if i in self.ids:
            self.ids.remove(i)
            return True
        return False


def test_device_can_only_unpair_itself():
    from server.modules.core import CoreModule

    m = CoreModule.__new__(CoreModule)
    m.ctx = type("Ctx", (), {"devices": _Devices()})()
    try:
        asyncio.run(m.revoke_device({"id": "bbb"}, _Client("aaa")))
    except ActionError:
        pass
    else:
        raise AssertionError("device aaa removed device bbb")
    assert m.ctx.devices.ids == {"aaa", "bbb"}
    assert asyncio.run(m.revoke_device({"id": "aaa"}, _Client("aaa")))
    assert m.ctx.devices.ids == {"bbb"}
    assert asyncio.run(m.revoke_device({}, _Client("bbb")))  # no id: unpair yourself
    assert m.ctx.devices.ids == set()


# ---- per-device themes ---------------------------------------------------------------
def test_device_themes():
    import json

    from server import security, themes

    # devices.json from an older version: no "theme", plus an unknown key from the future
    security.DEVICES_PATH.parent.mkdir(parents=True, exist_ok=True)
    security.DEVICES_PATH.write_text(json.dumps([{"id": "old1", "name": "Dock", "token_hash": "0" * 64,
                                                   "created": 1.0, "last_seen": 1.0, "future": True}]), "utf-8")
    store = security.DeviceStore()
    assert store.list()[0]["theme"] == themes.DEFAULT
    seen = []
    store.on_change(lambda d: seen.append((d.id, d.theme)))
    store.set_theme("old1", "nightshift")
    assert seen == [("old1", "nightshift")] and store.list()[0]["theme"] == "nightshift"
    try:
        store.set_theme("old1", "<script>")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown theme accepted")
    assert security.DeviceStore().list()[0]["theme"] == "nightshift"  # saved
    # re-pairing keeps the theme; a brand-new device starts on the default
    dev, _ = store.add("Dock", replaces="old1")
    assert dev.theme == "nightshift"
    new, _ = store.add("Other")
    assert new.theme == themes.DEFAULT
    assert themes.clean("nope") == themes.DEFAULT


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
