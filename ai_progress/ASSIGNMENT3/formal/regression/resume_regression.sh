#!/bin/zsh
# Package 23 resume: only the missing After cases (run_a3 skips complete results), same settings, then post-processing.
set -u
cd "$(dirname "$0")/../../../.."
P=~/Documents/RiskScope_work/CrossDomainRiskAgent/.venv/bin/python
F=ai_progress/ASSIGNMENT3/formal/regression
export OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b
prog() { echo "$(date '+%Y-%m-%dT%H:%M:%S%z') $*" >> $F/progress.txt; }
prog "resume after (2be6c15, flag on): missing cases only"
$P ai_progress/ASSIGNMENT3/tools/run_a3.py --arm after --ref 2be6c15 --flag on \
   --ids BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23 --runs 2 --out $F --llm >> $F/run.log 2>&1
prog "resume after exit=$? ($(grep -c ': ok' $F/run.log) ok lines total; expected 48)"
prog "DONE"
exec $F/postprocess_regression.sh none
