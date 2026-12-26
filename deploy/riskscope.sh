#!/usr/bin/env bash
# Portable Podman driver (Linux / macOS). Usage: deploy/riskscope.sh {build|up|smoke|demo|restart-test|creds|down|purge|srchash|test}
# Only ever touches resources whose names match riskscope-portable* AND that carry the
# io.riskscope.portable=1 ownership label. Production (riskscope / riskscope_runtime / :8000 /
# riskscope-poc:*) is rejected.
set -euo pipefail
cd "$(dirname "$0")/.."
NAME=${RS_NAME:-riskscope-portable}; VOL=${RS_VOLUME:-riskscope_portable_data}; PORT=${RS_PORT:-8100}
IMAGE=${RS_IMAGE:-localhost/riskscope-portable:1.0}
LABEL=io.riskscope.portable=1
die() { echo "REFUSED: $*" >&2; exit 3; }
[[ "$NAME" =~ ^riskscope-portable[a-z0-9_.-]*$ ]] || die "container name must match riskscope-portable*"
[[ "$VOL" =~ ^riskscope_portable[a-z0-9_.-]*$ ]] || die "volume name must match riskscope_portable*"
[[ "$IMAGE" =~ ^localhost/riskscope-portable:[A-Za-z0-9_.-]+$ ]] || die "image must be localhost/riskscope-portable:<tag> (production riskscope-poc:* is protected)"
[[ "$PORT" =~ ^[0-9]+$ ]] && [ "$PORT" -ge 1024 ] && [ "$PORT" -le 65535 ] && [ "$PORT" != 8000 ] || die "port must be 1024-65535 and not 8000"
# Host-network mode is unsupported: the app binds 0.0.0.0:8000 (production port) and cannot be remapped.
[ "${RS_HOST_NETWORK:-0}" = 0 ] || die "RS_HOST_NETWORK is not supported; set OLLAMA_HOST=0.0.0.0 for Ollama and use the default gateway URL"
export OLLAMA_URL=${OLLAMA_URL:-http://host.containers.internal:11434}
OLLAMA_MODEL=${OLLAMA_MODEL:-qwen3:8b}; TIMEOUT=${OLLAMA_REPLY_TIMEOUT_SECONDS:-120}
# package A35: these four default to on (matching every real-machine evaluation
# this build was validated with, see ai_progress/FINAL/U1_SERIES_CANDIDATE.md) --
# set e.g. RS_ADVICE_VERIFY=0 before calling this script to turn one back off.
ADVICE_VERIFY=${RS_ADVICE_VERIFY:-1}; UNIT_REFERENCE=${RS_UNIT_REFERENCE:-1}
SINGLE_VERDICT=${RS_SINGLE_VERDICT:-1}; VERDICT_CHECK=${RS_VERDICT_CHECK:-1}; VERDICT_VOTE=${RS_VERDICT_VOTE:-1}; ARITH_CHECK=${RS_ARITH_CHECK:-1}; ADVICE_NOTE=${RS_ADVICE_NOTE:-0}

owned() { # $1=container|volume $2=name : ok if absent OR labeled ours
  if [ "$1" = container ]; then podman container exists "$2" 2>/dev/null || return 0
    [ "$(podman container inspect "$2" --format '{{index .Config.Labels "io.riskscope.portable"}}')" = 1 ]
  else podman volume exists "$2" 2>/dev/null || return 0
    [ "$(podman volume inspect "$2" --format '{{index .Labels "io.riskscope.portable"}}')" = 1 ]; fi
}
require_owned() { owned container "$NAME" || die "container $NAME exists but is not owned by this kit"
                  owned volume "$VOL" || die "volume $VOL exists but is not owned by this kit"; }
snap() { podman exec "$NAME" python -c "
import hashlib,sqlite3
c=open('/app/runtime/demo_credentials.json','rb').read()
db=sqlite3.connect('/app/runtime/agent.sqlite3')
ids=','.join(sorted(r[0] for r in db.execute('select id from analyses')))
print(hashlib.sha256(c).hexdigest(), hashlib.sha256(ids.encode()).hexdigest(), len(ids.split(',')) if ids else 0)"; }

# Fingerprint of everything baked into the image (code, requirements, Containerfile,
# seed data, scripts). Start_RiskScope.command compares it with the running
# container's image label so an updated checkout is rebuilt instead of silently
# reusing an older container (the volume, i.e. the data, is kept).
srchash() { find app scripts data Containerfile requirements.txt -type f -not -path '*/__pycache__/*' -not -name '*.pyc' -not -name '.DS_Store' 2>/dev/null \
            | LC_ALL=C sort | while IFS= read -r f; do printf '%s %s\n' "$f" "$(tr -d '\r' < "$f" | shasum -a 256 | cut -c1-64)"; done \
            | shasum -a 256 | cut -c1-16; }

case "${1:-}" in
 srchash) srchash ;;
 build) case "${RS_PLATFORM:-$(uname -m)}" in x86_64|amd64|linux/amd64) PLAT=linux/amd64;; arm64|aarch64|linux/arm64) PLAT=linux/arm64;; *) PLAT=;; esac
        podman build ${PLAT:+--platform "$PLAT"} --label io.riskscope.source="$(srchash)" -t "$IMAGE" -f Containerfile . ;;
 up) require_owned
     podman volume exists "$VOL" || podman volume create --label "$LABEL" "$VOL" >/dev/null
     podman container exists "$NAME" && podman rm -f "$NAME" >/dev/null
     podman run -d --name "$NAME" --label "$LABEL" --restart=unless-stopped -p 127.0.0.1:$PORT:8000 \
       --add-host=host.containers.internal:host-gateway -v "$VOL:/app/runtime" \
       -e OLLAMA_URL="$OLLAMA_URL" -e OLLAMA_MODEL="$OLLAMA_MODEL" -e OLLAMA_REPLY_TIMEOUT_SECONDS="$TIMEOUT" \
       -e RS_ADVICE_VERIFY="$ADVICE_VERIFY" -e RS_UNIT_REFERENCE="$UNIT_REFERENCE" \
       -e RS_SINGLE_VERDICT="$SINGLE_VERDICT" -e RS_VERDICT_CHECK="$VERDICT_CHECK" -e RS_VERDICT_VOTE="$VERDICT_VOTE" -e RS_ARITH_CHECK="$ARITH_CHECK" -e RS_ADVICE_NOTE="$ADVICE_NOTE" "$IMAGE" >/dev/null
     for i in $(seq 1 30); do
       [ "$(podman container inspect "$NAME" --format '{{.State.Running}}')" = true ] && curl -fs "http://127.0.0.1:$PORT/health" && echo && exit 0; sleep 2; done
     echo "health check failed"; podman logs "$NAME"; exit 1 ;;
 demo) require_owned; podman exec "$NAME" python scripts/demo_scenarios.py ;;
 smoke) require_owned; podman exec "$NAME" python scripts/portable_smoke.py ;;
 restart-test) require_owned
     rc1=0; podman exec "$NAME" python scripts/portable_smoke.py || rc1=$?   # creates an analysis first; persistence is checked regardless
     before=$(snap)
     podman restart "$NAME" >/dev/null; sleep 8
     after=$(snap)
     [ "$before" = "$after" ] || { echo "PERSISTENCE FAIL: credentials hash / analysis records changed across restart"; exit 1; }
     echo "PERSISTENCE OK: credentials hash and $(echo "$after" | cut -d' ' -f3) saved analysis record(s) identical after restart"
     rc2=0; podman exec "$NAME" python scripts/portable_smoke.py || rc2=$?
     [ "$rc1" = 0 ] && [ "$rc2" = 0 ] || { echo "restart-test: persistence ok but smoke rc=$rc1/$rc2 (see RESULT lines)"; exit 1; } ;;
 creds) require_owned; echo "(secrets) ->" >&2; podman exec "$NAME" cat /app/runtime/demo_credentials.json ;;
 test) # whole pytest suite in a throwaway python:3.12-slim container, so no local Python 3.10+ is needed
       # (macOS ships Python 3.9, too old for pytest 9). The checkout is mounted read-only and copied
       # inside the container; nothing is written back and no riskscope container/volume is involved.
     podman run --rm --security-opt label=disable -v "$PWD":/src:ro docker.io/library/python:3.12-slim sh -c '
       mkdir /w && tar -C /src --exclude=./.git --exclude=./.venv --exclude=./runtime -cf - . | tar -C /w -xf - && cd /w \
       && pip install -q --disable-pip-version-check --root-user-action=ignore -r requirements-dev.txt \
       && AGENT_DB_PATH=/tmp/rs_test.sqlite3 AGENT_CREDENTIALS_PATH=/tmp/rs_test.json python -m pytest -q -p no:cacheprovider -k "not opportunistic"' ;;
 down) require_owned; podman container exists "$NAME" && podman rm -f "$NAME" ;;
 purge) require_owned
     podman container exists "$NAME" && podman rm -f "$NAME" >/dev/null
     podman volume exists "$VOL" && podman volume rm "$VOL" ;;
 *) echo "usage: $0 {build|up|smoke|demo|restart-test|creds|down|purge|srchash|test}"; exit 2 ;;
esac
