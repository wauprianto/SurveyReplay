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
# git archive includes no .git directory, .env, untracked files or data.
# Only the reviewed package source and explicit build files are sent.
git archive --format=tar "$tree" -- pyproject.toml LICENSE README.md src/surveyreplay \
    packaging/docker/Dockerfile packaging/docker/build.lock packaging/docker/core.lock packaging/docker/studio-extra.lock |
    docker build --target "$target" -f packaging/docker/Dockerfile -t "surveyreplay-local:$target" "${args[@]}" -
# Display the exact reviewed source identity and resulting image ID locally.
echo "Source tree: $tree"
docker image inspect --format '{{.Id}}' "surveyreplay-local:$target"
