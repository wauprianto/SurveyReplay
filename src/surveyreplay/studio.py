"""Stateless loopback UI. No connector endpoint, database or analytics."""

from __future__ import annotations

import io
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

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if (
            request.headers.get("x-replay") != "studio"
            or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
        ):
            return Response(status_code=403)
        if not size.isdigit() or len(size) > 10 or int(size) > 3 * MAX_FILE + 65536:
            return Response(status_code=413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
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
    return html(scenario(), "id" if lang == "id" else "en", "studio.html")


@app.get("/style.css")
def css():
    return Response(
        files("surveyreplay").joinpath("web/style.css").read_bytes(),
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
    if params.get("mode") == "example":
        result = scenario(
            int(params.get("age", "18")), "weighted" in params, "areas" in params
        )
    else:
        if not {"before", "after"} <= uploads.keys():
            raise ReplayError("Two forms are required")
        options = {
            key: params.get(key, "").strip() or None
            for key in ("target", "positive", "weight", "group")
        }
        result = audit(**uploads, **options)
    fmt = params.get("fmt", "fragment")
    lang = params.get("lang", "en")
    if fmt == "fragment":
        return HTMLResponse(html(result, lang, "report.html"))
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
        fields = {k: v for k, v in body.items() if isinstance(v, str)}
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
