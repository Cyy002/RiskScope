#!/bin/zsh
# Package 23: post-processing of the formal regression run. Waits (in this background
# shell, not in the agent) for the launcher to exit, verifies completeness, then runs
# layer 1 -> judge (both note variants) -> M5 replay -> metrics. Does NOT fill any
# human adjudication; only writes the adjudication template.
set -u
cd "$(dirname "$0")/../../../.."
P=~/Documents/RiskScope_work/CrossDomainRiskAgent/.venv/bin/python
T=ai_progress/ASSIGNMENT3/tools
F=ai_progress/ASSIGNMENT3/formal/regression
LAUNCH_PID=${1:?launcher pid}
prog() { echo "$(date '+%Y-%m-%dT%H:%M:%S%z') [post] $*" >> $F/progress.txt; }
[ "$LAUNCH_PID" = none ] || while kill -0 $LAUNCH_PID 2>/dev/null; do sleep 60; done
CHECK=$($P - <<'PY'
import json, glob
bad, n = [], 0
for arm in ('before', 'after'):
    for k in (1, 2):
        try:
            m = json.load(open(f'ai_progress/ASSIGNMENT3/formal/regression/{arm}/run{k}/manifest.json'))
        except OSError:
            bad.append(f'{arm}/run{k}: no manifest'); continue
        for cid in 'BB01 BB02 BB04 BB05 BB06 BB07 BB10 BB11 BB13 BB14 BB16 BB23'.split():
            c = m.get('cases', {}).get(cid)
            if not c or c.get('status') != 'ok':
                bad.append(f'{arm}/run{k}/{cid}: {(c or {}).get("status")} {(c or {}).get("error")}')
            else:
                n += 1
print(f'ok={n} bad={len(bad)} ' + ' | '.join(bad))
PY
)
prog "completeness: $CHECK"
case "$CHECK" in
  ok=48\ bad=0*) ;;
  *) prog "STOP: incomplete -- post-processing not started; re-run of the missing cases needs claude-c"; exit 1;;
esac
export OLLAMA_URL=http://127.0.0.1:11434
prog "auto_checks start"
$P $T/a3_auto_checks.py --root $F --out-json $F/auto_checks.json --out-md $F/auto_checks.md >> $F/post.log 2>&1; prog "auto_checks exit=$?"
prog "judge (both variants, qwen3.6:27b) start"
JUDGE_MODEL=qwen3.6:27b caffeinate -i $P $T/a3_judge.py --root $F --judge-input both >> $F/post.log 2>&1; prog "judge exit=$?"
prog "m5_reasons start"
$P $T/a3_m5_reasons.py --root $F >> $F/post.log 2>&1; prog "m5_reasons exit=$?"
$P $T/a3_metrics.py --root $F --auto $F/auto_checks.json --adjudication-template $F/adjudication_template.csv \
   --out-json $F/metrics.json --out-md $F/metrics.md >> $F/post.log 2>&1; prog "metrics exit=$?"
prog "POST DONE"
