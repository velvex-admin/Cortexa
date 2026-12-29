"""The local server: loopback only, one window, no outside callers (D-04, D-45)."""

from __future__ import annotations

import asyncio
import contextlib
import ctypes
import fcntl
import os
import secrets
import sys
import traceback
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from cortexa import __version__
from cortexa.api import campaign, completing, evidence, expedition, faults, flights, laboratory, operating, programmes, proving, routes, search, service, shapes, sky, talk, unknown, works, yard
from cortexa.api.drives import apply_pending
from cortexa.api.services import Services
from cortexa.core.errors import CortexaError
from cortexa.core.ids import now_iso
from cortexa.core.settings import PORT, PROGRAM_ROOT, default_data_root

WEB = PROGRAM_ROOT / "apps" / "web" / "dist"
HOSTS = {"localhost", "127.0.0.1", "penguin.linux.test"}
COOKIE = "cortexa"
CLOSED = """<!doctype html><meta charset="utf-8"><title>Cortexa</title>
<style>body{background:#05070b;color:#e9edf3;font:18px/1.6 system-ui;display:grid;place-items:center;height:100vh;margin:0}
p{max-width:30rem;padding:2rem}</style>
<p>Cortexa is running, but this window has not been let in yet.<br>Open Cortexa once from its own icon in the launcher.</p>"""


class Door:
    """Checks every request before anything else sees it, and adds the isolation headers."""

    def __init__(self, app: ASGIApp, services: Services, port: int) -> None:
        self.app, self.s, self.port = app, services, port

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        refusal = self._check(request)

        async def with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                headers += [
                    (b"cross-origin-opener-policy", b"same-origin"), (b"cross-origin-embedder-policy", b"require-corp"),
                    (b"cross-origin-resource-policy", b"same-origin"), (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"no-referrer"),
                    (b"content-security-policy", b"default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
                                                 b"connect-src 'self' blob:; worker-src 'self' blob:; frame-ancestors 'none'"),
                ]
            await send(message)

        if refusal is not None:
            await refusal(scope, receive, with_headers)
            return
        await self.app(scope, receive, with_headers)

    def _check(self, r: Request) -> Response | None:
        host, _, port = r.headers.get("host", "").partition(":")
        if host not in HOSTS or (port and port != str(self.port)):
            return JSONResponse({"message": "Refused."}, 403)
        origin = r.headers.get("origin")
        if origin and origin not in {f"http://{h}:{self.port}" for h in HOSTS}:
            return JSONResponse({"message": "Refused."}, 403)
        if r.url.path == "/api/health":
            return None
        if (key := r.query_params.get("key")) and r.url.path == "/":
            if key == self.s.launch_key:
                go = RedirectResponse("/", 303)
                go.set_cookie(COOKIE, self.s.cookie, max_age=400 * 86400, httponly=True, samesite="strict")
                return go
        if not self.s.allowed(r.cookies.get(COOKIE)):
            return HTMLResponse(CLOSED, 403) if not r.url.path.startswith("/api") else JSONResponse({"message": "This window is not allowed."}, 403)
        return None


def create_app(root: Path | None = None, port: int = PORT) -> FastAPI:
    services = Services(root or default_data_root())

    @asynccontextmanager
    async def life(_: FastAPI) -> AsyncIterator[None]:
        services.start(asyncio.get_running_loop())
        yield
        await services.stop()

    app = FastAPI(title="Cortexa", version=__version__, lifespan=life, docs_url=None, redoc_url=None, openapi_url="/api/openapi.json")
    app.state.services = services
    app.add_middleware(Door, services=services, port=port)

    @app.exception_handler(CortexaError)
    async def plain(_: Request, e: CortexaError) -> JSONResponse:
        return JSONResponse({"message": e.message, **e.detail}, e.status)

    @app.exception_handler(RequestValidationError)
    async def wrong(_: Request, e: RequestValidationError) -> JSONResponse:
        where = ", ".join(str(x["loc"][-1]) for x in e.errors()[:3])
        return JSONResponse({"message": f"Something in that request is missing or wrong ({where})."}, 422)

    @app.exception_handler(Exception)
    async def unforeseen(r: Request, e: Exception) -> JSONResponse:
        """A fault in Cortexa itself: written to the log in full, told to the owner briefly."""
        with (services.paths.logs / "faults.log").open("a") as f:
            f.write(f"{now_iso()} {r.method} {r.url.path}\n{''.join(traceback.format_exception(e))}\n")
        return JSONResponse({"message": "Something went wrong inside Cortexa. Nothing was saved from that step; the details are in the log."}, 500)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"name": "Cortexa", "version": __version__, "status": "ok", "since": services.started_at}

    app.include_router(routes.router, prefix="/api")
    app.include_router(works.router, prefix="/api")
    app.include_router(flights.router, prefix="/api")
    app.include_router(shapes.router, prefix="/api")
    app.include_router(proving.router, prefix="/api")
    app.include_router(programmes.router, prefix="/api")
    app.include_router(operating.router, prefix="/api")
    app.include_router(evidence.router, prefix="/api")
    app.include_router(search.router, prefix="/api")
    app.include_router(completing.router, prefix="/api")
    app.include_router(yard.router, prefix="/api")
    app.include_router(unknown.router, prefix="/api")
    app.include_router(laboratory.router, prefix="/api")
    app.include_router(expedition.router, prefix="/api")
    app.include_router(talk.router, prefix="/api")
    app.include_router(service.router, prefix="/api")
    app.include_router(faults.router, prefix="/api")
    app.include_router(campaign.router, prefix="/api")
    app.include_router(sky.router, prefix="/api")
    app.include_router(programmes.mine, prefix="/api")

    if WEB.exists():
        app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

        @app.get("/{path:path}")
        def page(path: str) -> FileResponse:
            f = (WEB / path).resolve()
            if path and f.is_file() and WEB in f.parents:
                return FileResponse(f)
            return FileResponse(WEB / "index.html", headers={"cache-control": "no-cache"})

    return app


ALREADY = 75


def few_heaps() -> None:
    """Without this the C library keeps a separate store of freed memory for each of some sixty threads."""
    with contextlib.suppress(OSError, AttributeError):
        ctypes.CDLL("libc.so.6").mallopt(-8, 2)  # M_ARENA_MAX


def serve() -> None:
    import uvicorn

    few_heaps()

    port, root = int(os.environ.get("CORTEXA_PORT", PORT)), default_data_root()
    root.mkdir(parents=True, exist_ok=True)
    only = (root / "server.lock").open("w")
    try:
        fcntl.flock(only, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:  # the icon was clicked twice: the first one is already on its way
        print("Cortexa is already running with this world.", file=sys.stderr)
        sys.exit(ALREADY)
    (root / "server.pid").write_text(str(os.getpid()))
    key = secrets.token_urlsafe(24)
    os.environ["CORTEXA_KEY"] = key
    while True:
        problem = apply_pending(root)
        app = create_app(root, port)
        s: Services = app.state.services
        s.notice = problem or s.notice
        address = root / "launch.url"
        address.write_text(f"http://localhost:{port}/?key={key}\n")
        address.chmod(0o600)
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", access_log=False,
                                               timeout_graceful_shutdown=3))

        def stop(server: uvicorn.Server = server) -> None:
            server.should_exit = True

        s.stop_server = stop
        server.run()
        if not s.wants_restart:
            break


if __name__ == "__main__":
    serve()
