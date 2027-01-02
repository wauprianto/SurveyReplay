"""Explicit, read-only downloads for use outside Studio."""

from __future__ import annotations

import os
import re
import time
from http.client import HTTPException, HTTPSConnection
from pathlib import Path
from urllib.parse import quote, urlsplit

from .forms import MAX_FILE, load_form, responses
from .logic import ReplayError


def segment(value):
    if not value or value in {".", ".."} or not re.fullmatch(r"[\w.:-]+", value):
        raise ReplayError(
            "Provide a simple project, form, version or export identifier"
        )
    return quote(value, safe="")


def download(host, path, variable, scheme):
    try:
        url = urlsplit(host)
        port = url.port
    except (TypeError, ValueError):
        raise ReplayError("Use a trusted HTTPS server origin") from None
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or url.path not in {"", "/"}
        or url.query
        or url.fragment
        or not re.fullmatch(r"[\w.-]+(?::\d+)?", url.netloc)
    ):
        raise ReplayError("Use a trusted HTTPS server origin without a path")
    token = os.environ.get(variable, "").strip()
    if not re.fullmatch(r"[!-~]{1,8192}", token):
        raise ReplayError(f"Set {variable} in your environment")
    connection = HTTPSConnection(url.hostname, port=port, timeout=40)
    deadline = time.monotonic() + 60
    try:
        connection.request("GET", path, headers={"Authorization": f"{scheme} {token}"})
        response = connection.getresponse()
        if response.status != 200:
            raise ReplayError(
                f"Download returned HTTP {response.status}. Redirects are disabled"
            )
        # HTTPResponse.read1 can return EOF at a clean row boundary even when
        # Content-Length promised more bytes. Its length decreases on each read.
        expected = response.length
        if isinstance(expected, int) and expected > MAX_FILE:
            raise ReplayError("Unexpected response or file over 16 MiB")
        chunks = bytearray()
        while len(chunks) <= MAX_FILE:
            left = deadline - time.monotonic()
            if left <= 0:
                raise ReplayError("HTTPS request time budget exhausted")
            if connection.sock is not None:
                connection.sock.settimeout(min(40, left))
            chunk = response.read1(min(64 * 1024, MAX_FILE + 1 - len(chunks)))
            if not chunk:
                break
            chunks.extend(chunk)
        if time.monotonic() >= deadline:
            raise ReplayError("HTTPS request time budget exhausted")
        if isinstance(expected, int) and len(chunks) != expected:
            raise ReplayError("Incomplete download. Retry the export")
        body = bytes(chunks)
        if len(body) > MAX_FILE or not body or body.lstrip().startswith((b"<", b"{")):
            raise ReplayError("Unexpected response or file over 16 MiB")
        return body
    except (HTTPException, OSError):
        raise ReplayError(
            "HTTPS request failed. Verify your server and network"
        ) from None
    finally:
        connection.close()


def kobo(host, asset, export_id):
    path = (
        f"/api/v2/assets/{segment(asset)}/export-settings/{segment(export_id)}/data.csv"
    )
    return download(host, path, "KOBO_TOKEN", "Token")


def odk(host, project, form_id, version=None):
    prefix = f"/v1/projects/{segment(project)}/forms/{segment(form_id)}"
    path = prefix + (
        f"/versions/{segment(version)}.xlsx" if version else "/submissions.csv"
    )
    return download(host, path, "ODK_TOKEN", "Bearer")


def save_private(path, data, is_form=False):
    if is_form:
        load_form(data)
    else:
        responses(data)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with open(target, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
        stream.write(data)
