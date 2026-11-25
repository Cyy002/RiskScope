#!/bin/zsh
# Formal regression run (package 22): PREREGISTRATION §1.5 step 1 + PREREG_AMENDMENT_1.
# Before = 822b9f9 (flag off, forced by run_a3), After = 2be6c15 (flag on); 12 cases x 2 runs.
set -u
cd "$(dirname "$0")/../../../.."
P=~/Documents/RiskScope_work/CrossDomainRiskAgent/.venv/bin/python
T=ai_progress/ASSIGNMENT3/tools
F=ai_progress/ASSIGNMENT3/formal/regression
IDS=BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23
export OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b
prog() { echo "$(date '+%Y-%m-%dT%H:%M:%S%z') $*" >> $F/progress.txt; }
$P - <<'PY' > $F/RUN_INFO.json
import json, subprocess, urllib.request, datetime, platform
tags = json.load(urllib.request.urlopen('http://127.0.0.1:11434/api/tags'))
dig = {m['name']: m.get('digest') for m in tags['models'] if m['name'] in ('qwen3:8b', 'qwen3.6:27b')}
rev = lambda r: subprocess.run(['git', 'rev-parse', r], capture_output=True, text=True).stdout.strip()
print(json.dumps({'package': 22, 'purpose': 'formal regression run (PREREGISTRATION §1.5 step 1 + PREREG_AMENDMENT_1)',
  'started': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
  'before_ref': rev('822b9f9'), 'after_ref': rev('2be6c15'), 'runner_commit': rev('HEAD'),
  'answer_model': 'qwen3:8b', 'judge_model': 'qwen3.6:27b', 'model_digests': dig,
  'ollama_url': 'http://127.0.0.1:11434', 'cases': 'BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23',
  'runs': 2, 'python': platform.python_version()}, ensure_ascii=False, indent=1))
PY
prog "start before (822b9f9, flag off): 12 cases x 2 runs"
$P $T/run_a3.py --arm before --ids $IDS --runs 2 --out $F --llm >> $F/run.log 2>&1
prog "before exit=$? ($(grep -c ': ok' $F/run.log) ok lines so far)"
prog "start after (2be6c15, flag on): 12 cases x 2 runs"
$P $T/run_a3.py --arm after --ref 2be6c15 --flag on --ids $IDS --runs 2 --out $F --llm >> $F/run.log 2>&1
prog "after exit=$? ($(grep -c ': ok' $F/run.log) ok lines total; expected 48)"
prog "DONE"
