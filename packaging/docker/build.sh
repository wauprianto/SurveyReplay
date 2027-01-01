#!/usr/bin/env bash
# Build only local images from a reviewed, tracked Git commit/tree. No push.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
target=${1:-core}
ref=${2:-HEAD}
case "$target" in
    core) args=() ;;
    studio)
        if [[ "${3:-}" != "--accept-known-pillow-advisory" ]]; then
            printf '%s\n' "Studio has open Pillow advisory GHSA-rr9w-vmjp-9cg9; review SECURITY.md first." >&2
            exit 2
        fi
        args=(--build-arg ACCEPT_SCOPED_PILLOW_ADVISORY=GHSA-rr9w-vmjp-9cg9)
        ;;
    *) printf '%s\n' "Usage: packaging/docker/build.sh core|studio [commit-or-tree] [--accept-known-pillow-advisory]" >&2; exit 2 ;;
esac
command -v docker >/dev/null || { echo "Docker Engine is not installed." >&2; exit 1; }
# Refuse remote contexts, because a local-only build should not send sources
# to another computer. Use a local Linux/Unix socket.
if [[ -n "${DOCKER_HOST:-}" || -n "${DOCKER_CONTEXT:-}" ]]; then
    echo "Unset DOCKER_HOST and DOCKER_CONTEXT; select a trusted local context explicitly." >&2
    exit 1
fi
endpoint=$(docker context inspect --format '{{.Endpoints.docker.Host}}')
[[ "$endpoint" == unix://* ]] || { echo "Use a local Docker Unix socket, not a remote context." >&2; exit 1; }
docker info >/dev/null
tree=$(git rev-parse --verify --end-of-options "${ref}^{tree}")
commit=$(git rev-parse --verify --end-of-options "${ref}^{commit}" 2>/dev/null || true)
epoch=315532800 # UTC 1980-01-01, ZIP-safe reproducible epoch for an uncommitted tree.
archive_ref="$tree"
mtime=()
revision=()
if [[ -n "$commit" ]]; then
    epoch=$(git show -s --format=%ct "$commit")
    [[ "$epoch" =~ ^[0-9]+$ ]] && (( epoch >= 315532800 ))
    archive_ref="$commit" # Git commit archives have deterministic commit timestamps.
    revision=(--label "org.opencontainers.image.revision=$commit")
else
    # Git normally gives a raw tree the current time. Refuse if deterministic
    # timestamps cannot be requested by this installed version of Git.
    if ! (git archive -h 2>&1 || true) | grep -F -- '--mtime' >/dev/null; then
        echo "Reviewed raw trees require Git archive --mtime; use a commit instead." >&2
        exit 2
    fi
    mtime=(--mtime="@$epoch")
fi
version=$(git show "$tree:pyproject.toml" |
    python3 -c 'import re,sys,tomllib; value=tomllib.loads(sys.stdin.read())["project"]["version"]; assert re.fullmatch(r"[0-9A-Za-z.+!-]+",value); print(value)')
base=$(git show "$tree:packaging/docker/Dockerfile" |
    python3 -c 'import re,sys; m=re.findall(r"^FROM (docker.io/library/python:[^\s]+@sha256:[a-f0-9]{64}) AS base$",sys.stdin.read(),re.M); assert len(m)==1; print(m[0])')
archive=$(mktemp)
trap 'rm -f "$archive"' EXIT
# Only reviewed package files; no .git, .env, untracked files, credentials,
# project outputs, notebooks, tests or local datasets enter the image build.
git archive --format=tar "${mtime[@]}" "$archive_ref" -- pyproject.toml LICENSE README.md src/surveyreplay \
    packaging/docker/Dockerfile packaging/docker/build.lock packaging/docker/core.lock packaging/docker/studio-extra.lock > "$archive"
context_sha=$(sha256sum "$archive" | cut -d' ' -f1)
DOCKER_BUILDKIT=1 docker build --target "$target" -f packaging/docker/Dockerfile -t "surveyreplay-local:$target" \
    --build-arg "SOURCE_DATE_EPOCH=$epoch" \
    --label "org.opencontainers.image.version=$version" \
    --label "org.opencontainers.image.base.name=$base" \
    --label "io.github.wauprianto.surveyreplay.source-tree=$tree" \
    --label "io.github.wauprianto.surveyreplay.context-sha256=$context_sha" \
    --label "io.github.wauprianto.surveyreplay.source-date-epoch=$epoch" \
    "${revision[@]}" "${args[@]}" - < "$archive"
echo "Source tree: $tree"
# Local evidence, not a signed attestation or proof of bit-reproducible image.
docker image inspect "surveyreplay-local:$target" |
    python3 -c '
import json,sys
image=json.load(sys.stdin)[0]; labels=image["Config"]["Labels"]
tree,version,base,epoch,context,commit=sys.argv[1:]
expected={"org.opencontainers.image.version":version,
          "org.opencontainers.image.base.name":base,
          "io.github.wauprianto.surveyreplay.source-tree":tree,
          "io.github.wauprianto.surveyreplay.source-date-epoch":epoch,
          "io.github.wauprianto.surveyreplay.context-sha256":context}
if commit: expected["org.opencontainers.image.revision"]=commit
assert all(labels.get(k)==v for k,v in expected.items())
assert not commit or labels["org.opencontainers.image.revision"]==commit
assert commit or "org.opencontainers.image.revision" not in labels
print(json.dumps({"image_id":image["Id"],"architecture":image["Architecture"],
                  "os":image["Os"],"source_commit":commit or None,
                  "source_tree":tree,"version":version,"base_index":base,
                  "context_sha256":context,"source_date_epoch":int(epoch)},sort_keys=True))
' "$tree" "$version" "$base" "$epoch" "$context_sha" "$commit"
