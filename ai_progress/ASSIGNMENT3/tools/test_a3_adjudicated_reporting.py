"""Package 25: report AI adjudication and select sleep-free timing B; synthetic only."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_metrics as am
from test_a3_pipeline_rehearsal import _fixture


def test_cli_report_uses_timing_b_and_labels_nonhuman_adjudication(tmp_path):
    root, cases = _fixture(tmp_path)
    # Simulated sleep contaminates turn timing while manifest timing stays small.
    path = root / 'before/run1/G1.result.json'
    rec = json.loads(path.read_text())
    rec['turns'][0]['elapsed_s'] = 6000
    path.write_text(json.dumps(rec))
    adj = tmp_path / 'adj.csv'
    with open(adj, 'w', newline='') as fh:
        writer = csv.writer(fh)
        writer.writerow(['arm', 'run', 'case', 'm1', 'm2', 'm3', 'note'])
        for arm in ('before', 'after'):
            for cid in ('G1', 'G2', 'GC'):
                writer.writerow([arm, 1, cid, 0, 0, '0' if cid == 'GC' else '', '合成判定'])
    label = '非人工判定（盲化 AI 判定，裁定 8；Claude A）'
    out_json, out_md = tmp_path / 'metrics.json', tmp_path / 'metrics.md'
    assert am.main(['--root', str(root), '--cases', str(cases), '--adjudication', str(adj),
                    '--adjudication-label', label, '--out-json', str(out_json), '--out-md', str(out_md)]) == 0
    result = json.loads(out_json.read_text())
    text = out_md.read_text()
    assert result['reporting']['adjudication_label'] == label
    assert result['reporting']['m8_primary_timing'] == 'B'
    assert result['summary']['arms']['before']['M8']['wall_n'] == 3
    main, appendix = text.split('## 附錄：計時 A', 1)
    assert label in main and '（人工）' not in main
    assert '延遲（計時 B）中位 11.0 s／p90 11.0 s' in main
    pair_line = next(line for line in main.splitlines() if line.startswith('| G1 |'))
    assert '11.0' in pair_line and '6000.0' not in pair_line
    assert '4802.0' in appendix and '受睡眠污染' in appendix
    assert '沒有經過人工複核' in appendix and '尚未計算第二位判定者的一致性' in appendix
