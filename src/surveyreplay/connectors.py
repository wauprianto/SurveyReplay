"""Explicit, read-only downloads for use outside Studio."""

from __future__ import annotations

import os
import re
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
    url = urlsplit(host)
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
    if not token or not token.isascii() or not token.isprintable():
        raise ReplayError(f"Set {variable} in your environment")
    connection = HTTPSConnection(url.hostname, port=url.port, timeout=40)
    try:
        connection.request("GET", path, headers={"Authorization": f"{scheme} {token}"})
        response = connection.getresponse()
        if response.status != 200:
            raise ReplayError(
                f"Download returned HTTP {response.status}. Redirects are disabled"
            )
        body = response.read(MAX_FILE + 1)
        if len(body) > MAX_FILE or not body or body.lstrip().startswith((b"<", b"{")):
            raise ReplayError("Unexpected response or file over 16 MiB")
        return body
    except (HTTPException, OSError) as exc:
        raise ReplayError(
            "HTTPS request failed. Verify your server and network"
        ) from exc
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
