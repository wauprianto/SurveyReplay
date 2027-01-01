#!/usr/bin/env bash
# Native amd64/arm64 build and exact local runtime evidence. No emulation or push.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
ref=${1:-HEAD}
commit=$(git rev-parse --verify --end-of-options "${ref}^{commit}")
case "$(uname -m)" in
    x86_64) arch=amd64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) echo "Native Linux amd64/arm64 host required." >&2; exit 2 ;;
esac
[[ "$(uname -s)" == Linux ]]
[[ -z "${DOCKER_HOST:-}" && -z "${DOCKER_CONTEXT:-}" ]]
[[ "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" == unix://* ]]
daemon_arch=$(docker info --format '{{.Architecture}}')
case "$arch:$daemon_arch" in
  amd64:x86_64|amd64:amd64|arm64:aarch64|arm64:arm64) : ;;
  *) echo "Host/daemon architecture differs; not native." >&2; exit 2 ;;
esac
rc=0
packaging/docker/build.sh studio "$commit" >/dev/null 2>&1 || rc=$?
[[ "$rc" == 2 ]] # Deliberate opt-in remains required; never build Studio here.
packaging/docker/build.sh core "$commit"
[[ "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' surveyreplay-local:core)" == "linux/$arch" ]]
packaging/docker/verify-local.sh
args=(--pull=never --rm --network none --read-only --cap-drop ALL
      --security-opt no-new-privileges --pids-limit 128 --memory 512m --cpus 2
      --tmpfs /tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777
      --entrypoint /opt/surveyreplay/bin/python surveyreplay-local:core)
docker run "${args[@]}" -m pip check
expected=$(git show "$commit:pyproject.toml" | python3 -c 'import sys,tomllib; print(tomllib.loads(sys.stdin.read())["project"]["version"])')
docker run "${args[@]}" -c '
import importlib.metadata,importlib.util,os,socket,sys,surveyreplay
assert importlib.metadata.version("surveyreplay") == surveyreplay.__version__ == sys.argv[1]
assert os.getuid() == 10001 and os.getgid() == 10001
assert os.statvfs("/work").f_flag & os.ST_RDONLY
assert {n for _,n in socket.if_nameindex()} == {"lo"}
assert importlib.util.find_spec("PIL") is None
with open("/proc/self/status") as f:
    status=dict(line.split(":",1) for line in f if ":" in line)
assert int(status["CapEff"].strip(),16)==0 and status["NoNewPrivs"].strip()=="1"
' "$expected"
echo "Native core CLI verified for linux/$arch, commit $commit, version $expected. Nothing published."
