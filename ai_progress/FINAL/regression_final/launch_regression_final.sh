#!/bin/bash
# Real-model rerun of the 12-case A3 regression set (BB01..BB23, 2 runs) on the FINAL version
# dcc8be7 (= GitHub main), default v4 flags, same runner as the A3 formal regression. Written by the advisor.
set -u
G=/Users/haochenglin/Documents/RiskScope_work/CrossDomainRiskAgent/runtime/gen_eval
R=/Users/haochenglin/Developer/claude-c/rs_wt_runner
PY=/Users/haochenglin/Documents/RiskScope_work/CrossDomainRiskAgent/.venv/bin/python
REF=dcc8be7666b97142f60999f84b53ec9c5ed6882a
caffeinate -dims -w $$ &
echo "waiting for prof_final_gh to finish $(date '+%F %T')"
for i in $(seq 1 120); do grep -q '^=== done' /Users/haochenglin/Developer/claude-c/prof_final_gh.log 2>/dev/null && break; sleep 30; done
[ -e "$G/regression_v4" ] && { echo "regression_v4 exists; abort"; exit 1; }
[ -d /tmp/rs_ollama.lockdir ] && { echo "ollama lock held; abort"; exit 1; }
export OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b PYTHONDONTWRITEBYTECODE=1
cd "$R" || exit 1
echo "start $(date '+%F %T') ref=$REF"
"$PY" ai_progress/ASSIGNMENT3/tools/run_a3.py --arm after --ref "$REF" --flag on \
  --ids BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23 --runs 2 --out "$G/regression_v4" --llm
echo "run_a3 exit=$? $(date '+%F %T')"
