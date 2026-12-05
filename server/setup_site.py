"""A tiny plain-HTTP helper site (default port 8766).

The device can't open the HTTPS app until it trusts PadDock's certificate, so this site
guides a new device through setup and serves the certificate (the pages are in setup_page.py).
It also hosts the "Show pairing code" page opened from the tray icon, which only answers
requests from this PC itself.
"""
from __future__ import annotations

import io
from typing import Callable

import qrcode
import qrcode.image.svg
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__, certs
from .app import NoStaleCache, PrivateNetworkOnly
from .paths import WEB_DIR
from .setup_page import pairing_page, setup_page


def _is_loopback(request: Request) -> bool:
    return bool(request.client) and request.client.host in ("127.0.0.1", "::1")


def _qr_svg(data: str) -> str:
    img = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage, border=1)
    buf = io.BytesIO()
    img.save(buf)
    svg = buf.getvalue().decode()
    return svg[svg.index("<svg"):]


class LoopbackOnlyPaths:
    """The PC console (/console) and its UI files (/ui) only answer this PC."""

    PREFIXES = ("/console", "/ui")

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].startswith(self.PREFIXES):
            host = (scope.get("client") or ("", 0))[0]
            if host not in ("127.0.0.1", "::1"):
                await PlainTextResponse("The PadDock console only works on the PC itself.", status_code=403)(scope, receive, send)
                return
        await self.app(scope, receive, send)


def create_setup_app(get_state: Callable[[], dict], dock=None) -> FastAPI:
    """get_state() -> {"app_url", "setup_url", "https", "code", "host"}"""
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(LoopbackOnlyPaths)
    app.add_middleware(PrivateNetworkOnly)

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request):
        s = get_state()
        on_pc = _is_loopback(request)
        if dock is not None and not on_pc:
            dock.pairing.note("seen")  # a new device opened the setup page (shown in the console)
        body = setup_page(s, version=__version__, on_pc=on_pc, qr=_qr_svg(s["setup_url"]) if on_pc else "")
        return HTMLResponse(body, headers={"cache-control": "no-store"})

    @app.get("/icon.png")
    async def icon():
        return FileResponse(WEB_DIR / "icons" / "icon-192.png", media_type="image/png",
                            headers={"cache-control": "public, max-age=86400"})

    @app.get("/paddock-ca.crt")
    async def ca():
        return Response(
            certs.ca_cert_der(),
            media_type="application/x-x509-ca-cert",
            headers={"content-disposition": 'attachment; filename="PadDock-CA.crt"'},
        )

    @app.get("/local/pairing", response_class=HTMLResponse)
    async def local_pairing(request: Request):
        if not _is_loopback(request):
            return PlainTextResponse("Only available on the PC itself.", status_code=403)
        if request.query_params.get("open") and dock is not None:
            # Only when opened from the tray or this page's own button: another website can't
            # open pairing by linking here (browsers mark those requests as cross-site).
            if request.headers.get("sec-fetch-site", "none") in ("none", "same-origin"):
                dock.pairing.open()
            return RedirectResponse("/local/pairing", status_code=303)
        s = get_state()
        status = dock.pairing.status() if dock is not None else {"open": True, "left": 0}
        return HTMLResponse(pairing_page(s, qr=_qr_svg(s["setup_url"]), pairing=status), headers={"cache-control": "no-store"})

    # ---- PC management console (loopback only; its API needs the console key) ----
    if dock is not None:
        from .console import create_console_router

        app.include_router(create_console_router(dock))
        app.add_middleware(NoStaleCache)

        @app.get("/console")
        async def console_redirect():
            return RedirectResponse("/console/")

        app.mount("/console", StaticFiles(directory=WEB_DIR / "console", html=True), name="console")
        app.mount("/ui", StaticFiles(directory=WEB_DIR), name="ui")

    return app
