#!/usr/bin/env bash
# Smoke tests built images. No actual survey data, no remote registry, no push.
set -euo pipefail
command -v docker >/dev/null || { echo "Docker Engine unavailable; run on trusted local Linux." >&2; exit 1; }
[[ -z "${DOCKER_HOST:-}" && -z "${DOCKER_CONTEXT:-}" ]] || { echo "Select a trusted local Docker context." >&2; exit 1; }
[[ "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" == unix://* ]] || exit 1
common=(--read-only --cap-drop ALL --security-opt no-new-privileges --pids-limit 128 --memory 512m --cpus 2 --tmpfs /tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777)
core_id=${SURVEYREPLAY_CORE_IMAGE_ID:-$(docker image inspect surveyreplay-local:core --format '{{.Id}}')}
[[ "$core_id" =~ ^sha256:[a-f0-9]{64}$ ]] || { echo "Invalid local core image ID." >&2; exit 2; }
[[ "$(docker image inspect "$core_id" --format '{{.Id}}')" == "$core_id" ]]
core=(docker run --pull=never --rm --network none "${common[@]}" "$core_id")
"${core[@]}" --version
"${core[@]}" demo --format json | python3 -c 'import json,sys; r=json.load(sys.stdin); assert r["synthetic"] and r["result"]["before"]["estimate"] == 45 and r["result"]["after"]["estimate"] == 50'
# The core build has already executed pip check before uninstalling the
# installation-only tool. Verify the final venv's exact distribution metadata,
# runtime imports, restricted identity, and no leftover installer/Studio.
tree=$(docker image inspect "$core_id" --format '{{index .Config.Labels "io.github.wauprianto.surveyreplay.source-tree"}}')
[[ "$tree" =~ ^[a-f0-9]{40}$ ]]
repo=$(git -C "$(dirname "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)
expected=$(python3 - "$repo" "$tree" <<'PY'
import json, re, subprocess, sys, tomllib
repo, tree = sys.argv[1:]
def show(path):
    return subprocess.check_output(["git", "-C", repo, "show", f"{tree}:{path}"]).decode()
version = tomllib.loads(show("pyproject.toml"))["project"]["version"]
expected = {"surveyreplay": version}
for line in show("packaging/docker/core.lock").splitlines():
    if line.strip() and not line.startswith("#"):
        name, version = line.split()[0].split("==", 1)
        name = re.sub(r"[-_.]+", "-", name).lower()
        if name != "pip":
            expected[name] = version
print(json.dumps(expected, sort_keys=True))
PY
)
docker run --pull=never --rm --network none "${common[@]}" \
    --entrypoint /opt/surveyreplay/bin/python "$core_id" -c '
import importlib.metadata, importlib.util, json, os, re, sys
import defusedxml, et_xmlfile, jinja2, markupsafe, openpyxl, surveyreplay
observed = {}
for dist in importlib.metadata.distributions():
    name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
    assert name not in observed, name
    observed[name] = dist.version
assert observed == json.loads(sys.argv[1]), observed
assert os.getuid() == 10001 and os.getgid() == 10001
assert all(importlib.util.find_spec(name) is None for name in ("PIL", "fastapi", "pip"))
print("Exact final runtime packages and imports, no pip/Pillow/FastAPI:", observed)
' "$expected"
docker run --pull=never --rm --network none "${common[@]}" --entrypoint /usr/local/bin/python "$core_id" -c 'import importlib.util; assert importlib.util.find_spec("pip") is None'
echo "CLI core synthetic smoke passed."
if [[ "${1:-}" != "--studio-local" ]]; then
    echo "Studio not tested (opt in separately after reviewing the advisory)."
    exit 0
fi
# Native Linux Engine only. Docker Desktop host-network behavior unverified.
[[ "$(uname -s)" == Linux && "$(docker info --format '{{.OperatingSystem}}')" != *Docker\ Desktop* ]] || { echo "Native Linux Docker Engine required for this check." >&2; exit 1; }
# Use a kernel-assigned local ephemeral port, release immediately. If another
# process races and occupies it, the launched server exits; no data is sent.
port=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
name="surveyreplay-studio-smoke-$$-$RANDOM"
cleanup() { docker rm -f "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT
docker run --pull=never -d --name "$name" --network host "${common[@]}" surveyreplay-local:studio studio --port "$port" >/dev/null
python3 - "$port" "$name" <<'PY'
import http.client, socket, subprocess, sys, time
port, name = int(sys.argv[1]), sys.argv[2]
for _ in range(40):
    state = subprocess.check_output(["docker", "inspect", "--format", "{{.State.Running}}", name], text=True).strip()
    if state != "true":
        raise SystemExit("Studio container exited")
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=.2):
            break
    except OSError:
        time.sleep(.25)
else:
    raise SystemExit("Studio did not become ready")
conn = http.client.HTTPConnection("127.0.0.1",port,timeout=10)
conn.request("GET", "/")
response=conn.getresponse(); body=response.read()
assert response.status==200 and b"SurveyReplay" in body
assert response.getheader("Cache-Control")=="no-store"
assert "frame-ancestors 'none'" in response.getheader("Content-Security-Policy","")
conn.close()
# Positive same-origin example (locally generated synthetic data, no mount).
conn=http.client.HTTPConnection("127.0.0.1",port,timeout=10)
body=b"mode=example&fmt=json"
conn.request("POST","/run",body=body,headers={"X-Replay":"studio","Origin":f"http://127.0.0.1:{port}","Content-Type":"application/x-www-form-urlencoded","Content-Length":str(len(body))})
response=conn.getresponse()
import json
assert response.status==200 and "attachment" in response.getheader("Content-Disposition","")
report=json.loads(response.read())
assert report["result"]["before"]["estimate"]==45 and report["result"]["after"]["estimate"]==50
conn.close()
# Verify a cross-origin request cannot enter the upload path.
conn=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
conn.request("POST","/run",body=b"",headers={"Origin":"https://invalid.example","X-Replay":"studio","Content-Length":"0"})
response=conn.getresponse(); response.read()
assert response.status==403
conn.close()
# Assert the listener has not been bound to a wildcard host interface.
# /proc/net/tcp entries are little-endian IPv4. No access outside loopback.
listeners = subprocess.check_output(["docker","exec",name,"/opt/surveyreplay/bin/python","-c",
    "print(open('/proc/net/tcp').read()); print(open('/proc/net/tcp6').read())"],text=True)
address_hex=f"{port:04X}"
local = [line.split()[1].split(":")[0] for line in listeners.splitlines()
         if len(line.split()) > 3 and line.split()[3]=="0A" and line.split()[1].endswith(":"+address_hex)]
assert local == ["0100007F"], local
print("Loopback HTTP, origin rejection and listener checks passed.")
PY
