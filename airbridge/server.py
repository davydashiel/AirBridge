import io
import os
import secrets
import tempfile
import time
from contextlib import asynccontextmanager
from pathlib import Path

import qrcode
from qrcode.image.svg import SvgPathImage
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from .storage import publish, safe_name


class Offer(BaseModel):
    name: str = Field(min_length=1, max_length=512)
    size: int = Field(ge=0, le=10 * 1024**3)


def token():
    return secrets.token_urlsafe(32)


def create_app(ip, port, root=None):
    base = Path(root or Path.home() / "Downloads" / "AirBridge")
    inbox = Path(os.getenv("AIRBRIDGE_INBOX", base / "Received")).resolve()
    cache = Path(os.getenv("AIRBRIDGE_CACHE", base / "Cache")).resolve()
    for folder in (inbox, cache):
        folder.mkdir(parents=True, exist_ok=True)
    files = {}
    guest = None
    invite = token()
    expiry = time.monotonic() + 300
    local = f"127.0.0.1:{port}"
    lan = f"{ip}:{port}"

    @asynccontextmanager
    async def lifespan(app):
        with tempfile.TemporaryDirectory(dir=cache, ignore_cleanup_errors=True) as tmp:
            app.state.tmp = Path(tmp)
            yield

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.key = token()

    @app.middleware("http")
    async def guard(request, call_next):
        host = request.headers.get("host")
        origin = request.headers.get("origin")
        if host not in (local, lan) or (origin and origin != f"http://{host}"):
            return Response(status_code=403)
        res = await call_next(request)
        res.headers.update({"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                            "Content-Security-Policy": "default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
                            "Referrer-Policy": "no-referrer"})
        return res

    def role(r):
        if (r.client.host == "127.0.0.1" and r.headers["host"] == local
                and r.headers.get("authorization") == "Bearer " + app.state.key):
            return "pc"
        if guest and r.cookies.get("bridge") == guest:
            return "phone"
        raise HTTPException(401)

    @app.post("/api/pair")
    async def pair(r: Request, response: Response):
        nonlocal guest, invite
        if not invite or time.monotonic() >= expiry or r.headers.get("x-invite") != invite:
            raise HTTPException(403)
        guest, invite = token(), None
        response.set_cookie("bridge", guest, httponly=True, samesite="strict", path="/api")
        return {"ok": True}

    @app.get("/api/state")
    async def state(r: Request):
        who = role(r)
        result = dict(role=who, paired=bool(guest), files=list(files.values()))
        if who == "pc":
            result.update(inbox=str(inbox), address=f"http://{lan}",
                          seconds=max(0, int(expiry - time.monotonic())))
        return result

    @app.get("/api/qr")
    async def qr(r: Request):
        if role(r) != "pc" or not invite or time.monotonic() >= expiry:
            raise HTTPException(403)
        buf = io.BytesIO()
        qrcode.make(f"http://{lan}/#pair={invite}", image_factory=SvgPathImage).save(buf)
        return Response(buf.getvalue(), media_type="image/svg+xml")

    @app.post("/api/reset")
    async def reset(r: Request):
        nonlocal guest, invite, expiry
        if role(r) != "pc":
            raise HTTPException(403)
        guest, invite, expiry = None, token(), time.monotonic() + 300
        files.clear()
        return {"ok": True}

    @app.post("/api/offer")
    async def offer(r: Request, data: Offer):
        who = role(r)
        if not guest or len(files) >= 500:
            raise HTTPException(409)
        key = secrets.token_hex(16)
        files[key] = dict(id=key, name=safe_name(data.name), size=data.size,
                          sender=who, status="waiting" if who == "phone" else "approved")
        return files[key]

    @app.post("/api/decision/{key}/{choice}")
    async def decide(r: Request, key: str, choice: str):
        item = files.get(key)
        if role(r) != "pc":
            raise HTTPException(403)
        if not item or item["status"] != "waiting" or choice not in ("approve", "reject"):
            raise HTTPException(409)
        item["status"] = "approved" if choice == "approve" else "rejected"
        return item

    @app.put("/api/upload/{key}")
    async def upload(r: Request, key: str):
        who = role(r)
        item = files.get(key)
        if not item or item["sender"] != who or item["status"] != "approved":
            raise HTTPException(403)
        item["status"] = "sending"
        folder = inbox if who == "phone" else app.state.tmp
        part = folder / (key + ".part")
        try:
            total = 0
            with part.open("xb") as out:
                async for chunk in r.stream():
                    total += len(chunk)
                    if total > item["size"] or key not in files:
                        raise HTTPException(409)
                    await run_in_threadpool(out.write, chunk)
            if total != item["size"] or key not in files:
                raise HTTPException(409)
            if who == "phone":
                item["name"] = publish(part, folder, item["name"]).name
                item["status"] = "saved"
            else:
                part.rename(folder / key)
                item["status"] = "ready"
            return item
        except OSError:
            raise HTTPException(507, "Check storage permissions, filesystem and free space")
        finally:
            if item["status"] == "sending":
                item["status"] = "failed"
            part.unlink(missing_ok=True)

    @app.get("/api/download/{key}")
    async def download(r: Request, key: str):
        item = files.get(key)
        if role(r) != "phone" or not item or item["status"] != "ready":
            raise HTTPException(403)
        return FileResponse(app.state.tmp / key, filename=item["name"],
                            media_type="application/octet-stream")

    app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
    return app


