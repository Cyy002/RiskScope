"""The evaluation generator and scorer v2 (tools/) are part of the final
submission so the generated-case results can be reproduced: the same seed must
give byte-identical cases, and the scorer must score a reply it is given."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _gen(seed, n=20):
    out = subprocess.run([sys.executable, str(ROOT / 'tools' / 'gen_eval_cases.py'), '--n', str(n), '--seed', str(seed)],
                         check=True, capture_output=True, text=True).stdout
    return [json.loads(l) for l in out.splitlines() if l.strip()]


def test_same_seed_same_cases():
    a, b = _gen(20261216), _gen(20261216)
    assert a == b and len(a) == 20
    assert _gen(1) != a


def test_scorer_loads():
    spec = importlib.util.spec_from_file_location('score_generated', ROOT / 'tools' / 'score_generated.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.final_conclusion('分析……\n最終結論：不可行，11 天 ＞ 10 天。') == '不可行'
    assert mod.final_conclusion('分析……\n最終結論：可行，72,000 元 ＜ 80,000 元。') == '可行'
