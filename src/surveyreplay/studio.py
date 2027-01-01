"""Stateless loopback UI. No connector endpoint, database or analytics."""

from __future__ import annotations

import io
import ipaddress
import zipfile
from importlib.resources import files

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .demo import demo, form, sample, xlsx
from .engine import audit
from .forms import MAX_FILE
from .logic import ReplayError
from .reports import MIME, html, render
from .review import export_bundle, make_snapshot
from .studio_demo import synthetic_replay

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


class ContentLimitMiddleware:
    """Check actual receive bytes, not just the declared Content-Length."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        headers = dict(scope["headers"])
        declared = headers.get(b"content-length", b"")
        # The outer guard rejects invalid or absent lengths.
        limit = (
            min(int(declared), 3 * MAX_FILE + 65536)
            if declared.isdigit() and len(declared) <= 10
            else 0
        )
        received = 0

        async def bounded_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    raise HTTPException(
                        413, detail="Request exceeds the declared size limit"
                    )
                if not message.get("more_body", False) and received != limit:
                    raise HTTPException(
                        400, detail="Request body size does not match Content-Length"
                    )
            return message

        await self.app(scope, bounded_receive, send)


app.add_middleware(ContentLimitMiddleware)


@app.middleware("http")
async def guard(request: Request, call_next):
    def secured(status):
        return Response(
            status_code=status,
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
            },
        )

    try:
        if (
            request.client is None
            or not ipaddress.ip_address(request.client.host).is_loopback
        ):
            return secured(403)
    except ValueError:
        return secured(403)
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if (
            request.headers.getlist("x-replay") != ["studio"]
            or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
            or request.headers.getlist("origin")
            not in ([], [f"{request.url.scheme}://{request.headers.get('host', '')}"])
        ):
            return secured(403)
        if (
            len(request.headers.getlist("content-length")) != 1
            or not size.isascii()
            or not size.isdigit()
            or len(size) > 10
            or int(size) > 3 * MAX_FILE + 65536
        ):
            return secured(413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; "
        "base-uri 'none'; form-action 'self'"
    )
    return response


def scenario(age=18, weighted=False, areas=False):
    if age not in range(15, 25):
        raise ReplayError("Age must be between 15 and 24")
    return demo(
        age=age, weight="weight" if weighted else None, group="area" if areas else None
    )


@app.get("/", response_class=HTMLResponse)
def home(lang: str = "en"):
    return html(
        scenario(),
        "id" if lang == "id" else "en",
        "studio.html",
        replay=synthetic_replay(18),
    )


@app.get("/style.css")
def css():
    return Response(
        files("surveyreplay").joinpath("web/style.css").read_bytes(),
        media_type="text/css",
    )


@app.get("/studio.css")
def studio_css():
    return Response(
        files("surveyreplay").joinpath("web/studio.css").read_bytes(),
        media_type="text/css",
    )


@app.get("/studio.js")
def js():
    return Response(
        files("surveyreplay").joinpath("web/studio.js").read_bytes(),
        media_type="text/javascript",
    )


@app.get("/examples.zip")
def example_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("before.xlsx", xlsx(form(15)))
        z.writestr("after.xlsx", xlsx(form(18)))
        z.writestr("responses.csv", sample())
    return Response(
        buf.getvalue(),
        media_type="application/zip",
        headers={
            "Content-Disposition": "attachment; filename=surveyreplay-examples.zip"
        },
    )


def process(params, uploads):
    age = None
    if params.get("mode") == "example":
        age = int(params.get("age", "18"))
        result = scenario(age, "weighted" in params, "areas" in params)
    else:
        if not {"before", "after"} <= uploads.keys():
            raise ReplayError("Two forms are required")
        options = {
            key: params.get(key, "").strip() or None
            for key in ("target", "positive", "weight", "group")
        }
        minimum = params.get("min_group_size", "").strip()
        if minimum:
            try:
                options["min_group_size"] = int(minimum)
            except ValueError:
                raise ReplayError("Minimum group size must be an integer") from None
        result = audit(**uploads, **options)
    fmt = params.get("fmt", "fragment")
    lang = params.get("lang", "en")
    if fmt == "fragment":
        return HTMLResponse(
            html(
                result,
                lang,
                "studio_fragment.html",
                replay=synthetic_replay(age) if age is not None else None,
            )
        )
    if fmt == "review-bundle":
        # Explicit aliases, not uploaded IDs/labels; aggregate snapshot applies
        # its own whole-summary low-cell safeguards and omits response rows.
        snapshot = make_snapshot(result, "Original", "Revised")
        return Response(
            export_bundle([snapshot]),
            media_type="application/json",
            headers={
                "Content-Disposition": "attachment; filename=surveyreplay.review.json"
            },
        )
    if fmt not in MIME:
        raise ReplayError("Unknown report format")
    return Response(
        render(result, fmt, lang),
        media_type=MIME[fmt],
        headers={"Content-Disposition": f"attachment; filename=surveyreplay.{fmt}"},
    )


@app.post("/run")
async def run(request: Request):
    async with request.form(max_files=3, max_fields=14) as body:
        entries = body.multi_items()
        if len({key for key, _ in entries}) != len(entries):
            raise HTTPException(422, detail="Duplicate upload or form field")
        fields = {k: v for k, v in entries if isinstance(v, str)}
        uploads = {
            k: await v.read(MAX_FILE + 1)
            for k, v in body.items()
            if k in {"before", "after", "data"}
            and not isinstance(v, str)
            and v.filename
        }
    try:
        return await run_in_threadpool(process, fields, uploads)
    except (ReplayError, ValueError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc
