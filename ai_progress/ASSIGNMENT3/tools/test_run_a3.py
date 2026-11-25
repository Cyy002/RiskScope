"""Standalone tests for run_a3.py (no model is ever contacted).

  .venv/bin/python -m pytest -q ai_progress/ASSIGNMENT3/tools/test_run_a3.py

Uses only generic synthetic case files written to a temp dir, plus id
lookup of an existing dev benchmark id (BB01) to test resolution.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_a3  # noqa: E402


def _write_case(d, cid, turns=None):
    case = {'id': cid, 'domain': '通用', 'focus': 'custom',
            'question': '' if turns else '這是一個通用的測試問題，請評估風險。',
            'documents': [{'id': 'D1', 'title': '通用文件', 'body': '這是通用的測試文件內容。'}]}
    if turns:
        case['turns'] = turns
    p = Path(d) / f'{cid}.json'
    p.write_text(json.dumps(case, ensure_ascii=False), encoding='utf-8')
    return p


def _fake_execute(fail_ids=(), error_turn_ids=(), calls=None):
    def execute(*, app_root, case_id, case_path, flag, llm, timeout_s, work_dir):
        if calls is not None:
            calls.append((case_id, flag, llm))
        if case_id in fail_ids:
            return None, 'Traceback: boom', 1, 0.1
        case = json.loads(Path(case_path).read_text(encoding='utf-8'))
        n = len(case.get('turns') or [1])
        turns = [{'user': 'x', 'reply': 'y', 'advice_verify': None} for _ in range(n)]
        if case_id in error_turn_ids:
            turns[0] = {'user': 'x', 'error': 'RuntimeError: synthetic'}
        out = Path(work_dir) / f'{case_id}.result.json'
        out.write_text(json.dumps({'id': case_id, 'turns': turns}), encoding='utf-8')
        return out, '', 0, 0.2
    return execute


def _run(tmp_path, cases, execute, flag='on', arm='after', runs=1):
    return run_a3.run_arm(arm=arm, ref_hash='a' * 40, flag=flag, llm=False, runs=runs, cases=cases,
                          out=tmp_path / 'out', app_root=tmp_path, model='m', ollama_url='', timeout_s=10,
                          execute_case=execute, log=lambda m: None)


# --------------------------------------------------------------------------- case collection
def test_ids_are_resolved_in_default_benchmark_dirs():
    cases = run_a3.collect_cases(None, 'BB01')
    assert cases[0][0] == 'BB01' and cases[0][1].name == 'BB01.json'


def test_unknown_id_is_an_error(tmp_path):
    _write_case(tmp_path, 'G01')
    with pytest.raises(SystemExit):
        run_a3.collect_cases(str(tmp_path), 'G99')


def test_cases_dir_and_file_list(tmp_path):
    a, b = _write_case(tmp_path, 'G01'), _write_case(tmp_path, 'G02')
    assert [c for c, _ in run_a3.collect_cases(str(tmp_path), None)] == ['G01', 'G02']
    assert [c for c, _ in run_a3.collect_cases(f'{b},{a}', 'G02')] == ['G02']


def test_duplicate_ids_are_rejected(tmp_path):
    (tmp_path / 'x').mkdir()
    _write_case(tmp_path, 'G01')
    p = tmp_path / 'x' / 'other.json'
    p.write_text(json.dumps({'id': 'G01'}), encoding='utf-8')
    with pytest.raises(SystemExit):
        run_a3.collect_cases(f'{tmp_path / "G01.json"},{p}', None)


# --------------------------------------------------------------------------- execution, manifest, resume, isolation
def test_outputs_and_manifest(tmp_path):
    cases = [(c, _write_case(tmp_path, c)) for c in ('G01', 'G02')]
    counts = _run(tmp_path, cases, _fake_execute())
    assert counts == {'ran': 2, 'skipped': 0, 'failed': 0}
    run_dir = tmp_path / 'out' / 'after' / 'run1'
    rec = json.loads((run_dir / 'G01.result.json').read_text())
    assert rec['a3_runner']['tool'] == 'run_a3' and rec['a3_runner']['flag'] == 'on'
    m = json.loads((run_dir / 'manifest.json').read_text())
    assert m['ref'] == 'a' * 40 and m['flag'] == 'on' and m['llm'] is False
    assert m['python'] and m['executions'][0]['start'] and m['executions'][0]['end']
    assert m['cases']['G01']['sha256'] == run_a3.sha256_file(cases[0][1])
    assert m['cases']['G02']['status'] == 'ok'


def test_resume_skips_complete_results(tmp_path):
    cases = [(c, _write_case(tmp_path, c)) for c in ('G01', 'G02')]
    _run(tmp_path, cases, _fake_execute())
    calls = []
    counts = _run(tmp_path, cases, _fake_execute(calls=calls))
    assert counts == {'ran': 0, 'skipped': 2, 'failed': 0} and calls == []
    m = json.loads((tmp_path / 'out' / 'after' / 'run1' / 'manifest.json').read_text())
    assert len(m['executions']) == 2 and m['executions'][1]['skipped'] == ['G01', 'G02']


def test_one_failing_case_does_not_stop_the_batch_and_is_retried_on_resume(tmp_path):
    cases = [(c, _write_case(tmp_path, c)) for c in ('G01', 'G02', 'G03')]
    counts = _run(tmp_path, cases, _fake_execute(fail_ids={'G02'}))
    assert counts == {'ran': 2, 'skipped': 0, 'failed': 1}
    run_dir = tmp_path / 'out' / 'after' / 'run1'
    assert (run_dir / 'G02.error.log').read_text().startswith('no result')
    assert json.loads((run_dir / 'manifest.json').read_text())['cases']['G02']['status'] == 'failed'
    calls = []
    counts = _run(tmp_path, cases, _fake_execute(calls=calls))
    assert [c[0] for c in calls] == ['G02'] and counts['ran'] == 1 and counts['skipped'] == 2


def test_errored_turn_counts_as_failed_and_incomplete(tmp_path):
    cases = [('G01', _write_case(tmp_path, 'G01'))]
    counts = _run(tmp_path, cases, _fake_execute(error_turn_ids={'G01'}))
    assert counts['failed'] == 1
    assert not run_a3.result_is_complete(tmp_path / 'out' / 'after' / 'run1' / 'G01.result.json', 1)


def test_multi_turn_case_completeness(tmp_path):
    p = _write_case(tmp_path, 'G05', turns=['第一輪通用問題', '第二輪通用問題'])
    _run(tmp_path, [('G05', p)], _fake_execute())
    final = tmp_path / 'out' / 'after' / 'run1' / 'G05.result.json'
    assert run_a3.result_is_complete(final, 2) and not run_a3.result_is_complete(final, 3)


def test_manifest_mismatch_is_refused(tmp_path):
    cases = [('G01', _write_case(tmp_path, 'G01'))]
    _run(tmp_path, cases, _fake_execute(), flag='on')
    with pytest.raises(SystemExit):
        _run(tmp_path, cases, _fake_execute(), flag='off')


def test_runs_and_cases_are_serial_in_plan_order(tmp_path):
    cases = [(c, _write_case(tmp_path, c)) for c in ('G01', 'G02')]
    calls = []
    _run(tmp_path, cases, _fake_execute(calls=calls), runs=2)
    assert [c[0] for c in calls] == ['G01', 'G02', 'G01', 'G02']
    items = run_a3.plan(['before', 'after'], 2, cases)
    assert [(a, k, c) for a, k, c, _ in items][:3] == [('before', 1, 'G01'), ('before', 1, 'G02'), ('before', 2, 'G01')]


# --------------------------------------------------------------------------- CLI / dry-run
def test_after_arm_requires_ref_and_flag():
    with pytest.raises(SystemExit):
        run_a3.main(['--arm', 'after', '--ids', 'BB01', '--dry-run'])


def test_dry_run_lists_items_and_does_not_execute(tmp_path, capsys, monkeypatch):
    _write_case(tmp_path, 'G01')
    monkeypatch.setattr(run_a3, 'run_arm', lambda **k: (_ for _ in ()).throw(AssertionError('must not run')))
    assert run_a3.main(['--arm', 'both', '--ref', 'HEAD', '--flag', 'on', '--cases', str(tmp_path),
                        '--runs', '3', '--llm', '--dry-run']) == 0
    out = capsys.readouterr().out
    assert out.count('\tG01\t') == 6 and '合計：6 次執行' in out


def test_estimate_cases_reads_no_files(capsys, monkeypatch):
    monkeypatch.setattr(run_a3, 'load_case', lambda p: (_ for _ in ()).throw(AssertionError('no file reads')))
    assert run_a3.main(['--arm', 'both', '--flag', 'on', '--estimate-cases', '4', '--runs', '3', '--llm',
                        '--dry-run']) == 0
    out = capsys.readouterr().out
    assert '合計：24 次執行' in out and '上限估計' in out


def test_estimate_without_flag_for_after_is_refused():
    with pytest.raises(SystemExit):
        run_a3.main(['--arm', 'both', '--estimate-cases', '4', '--dry-run'])


def test_estimate_uses_flag_on_only_for_after_arm():
    est = {'on': 100.0, 'off': 40.0, 'source': 't'}
    assert run_a3.estimate_seconds('after', 'on', 2, True, est) == 200.0
    assert run_a3.estimate_seconds('before', 'on', 1, True, est) == 40.0
    assert run_a3.estimate_seconds('after', 'off', 1, True, est) == 40.0
    assert run_a3.estimate_seconds('after', 'on', 1, False, est) == 2.0


# --------------------------------------------------------------------------- lock
def test_lock_acquire_release_and_stale_reclaim(tmp_path):
    lock = tmp_path / 'lockdir'
    with run_a3.OllamaLock('t', lock_dir=lock, poll_s=0.01):
        assert (lock / 'owner').read_text().split()[0] == str(os.getpid())
    assert not lock.exists()
    dead = subprocess.Popen([sys.executable, '-c', 'pass'])
    dead.wait()
    lock.mkdir()
    (lock / 'owner').write_text(f'{dead.pid} other 00:00:00')
    with run_a3.OllamaLock('t', lock_dir=lock, poll_s=0.01, max_wait_s=5):
        assert (lock / 'owner').read_text().split()[0] == str(os.getpid())


def test_lock_wait_is_bounded(tmp_path):
    lock = tmp_path / 'lockdir'
    lock.mkdir()
    (lock / 'owner').write_text(f'{os.getpid()} other 00:00:00')  # alive owner
    with pytest.raises(SystemExit):
        with run_a3.OllamaLock('t', lock_dir=lock, poll_s=0.01, max_wait_s=0.05):
            pass


# --------------------------------------------------------------------------- real subprocess, deterministic path
def test_default_execute_case_runs_real_run_cases_without_model(tmp_path):
    p = _write_case(tmp_path, 'G01')
    work = tmp_path / 'work'
    result, err, rc, _ = run_a3.default_execute_case(app_root=run_a3.REPO_ROOT, case_id='G01', case_path=p,
                                                     flag='on', llm=False, timeout_s=300, work_dir=work)
    assert rc == 0, err
    rec = json.loads(Path(result).read_text(encoding='utf-8'))
    assert rec['llm_enabled'] is False and len(rec['turns']) == 1
    assert 'advice_verify' in rec['turns'][0]  # added by the bootstrap (None without a model)
    assert rec['a3_bootstrap']['advice_verify_captured_turns'] == 1


# --------------------------------------------------------------------------- package 23: environment failures
def _diag_execute(status_for):
    def execute(*, app_root, case_id, case_path, flag, llm, timeout_s, work_dir):
        turns = [{'user': 'x', 'reply': 'y', 'advice_verify': None,
                  'llm_calls': [{'prompt': 'p', 'response': None, 'diag': {'status': status_for(case_id)}}]}]
        out = Path(work_dir) / f'{case_id}.result.json'
        out.write_text(json.dumps({'id': case_id, 'turns': turns}), encoding='utf-8')
        return out, '', 0, 0.2
    return execute


def _run_llm(tmp_path, cases, execute):
    return run_a3.run_arm(arm='after', ref_hash='a' * 40, flag='on', llm=True, runs=1, cases=cases,
                          out=tmp_path / 'out', app_root=tmp_path, model='m', ollama_url='http://x', timeout_s=10,
                          execute_case=execute, log=lambda m: None)


def test_unreachable_model_is_an_environment_failure_kept_aside_and_rerun(tmp_path):
    cases = [(c, _write_case(tmp_path, c)) for c in ('G01', 'G02')]
    counts = _run_llm(tmp_path, cases, _diag_execute(lambda c: 'connection_error' if c == 'G01' else 'http_error'))
    run_dir = tmp_path / 'out' / 'after' / 'run1'
    assert counts == {'ran': 1, 'skipped': 0, 'failed': 1}       # an HTTP error is model-side data, not an env failure
    assert not (run_dir / 'G01.result.json').exists() and list(run_dir.glob('G01.env_failed.*.json'))
    m = json.loads((run_dir / 'manifest.json').read_text())
    assert m['cases']['G01']['status'] == 'failed' and 'environment failure' in m['cases']['G01']['error']
    calls = []

    def ok(**k):
        calls.append(k['case_id'])
        return _diag_execute(lambda c: 'success')(**k)
    counts = _run_llm(tmp_path, cases, ok)
    assert calls == ['G01'] and counts == {'ran': 1, 'skipped': 1, 'failed': 0}


def test_result_with_connection_error_is_incomplete_only_in_llm_mode(tmp_path):
    p = tmp_path / 'G01.result.json'
    p.write_text(json.dumps({'id': 'G01', 'a3_runner': {'tool': run_a3.TOOL_MARK}, 'turns': [
        {'reply': 'y', 'llm_calls': [{'diag': {'status': 'connection_error'}}]}]}), encoding='utf-8')
    assert run_a3.result_is_complete(p, 1) and not run_a3.result_is_complete(p, 1, llm=True)


def test_main_refuses_to_start_when_model_server_is_down(tmp_path, monkeypatch):
    _write_case(tmp_path, 'G01')
    monkeypatch.setenv('OLLAMA_URL', 'http://127.0.0.1:9')
    monkeypatch.setattr(run_a3, 'ollama_reachable', lambda url, timeout=5: False)
    monkeypatch.setattr(run_a3, 'run_arm', lambda **k: (_ for _ in ()).throw(AssertionError('must not run')))
    with pytest.raises(SystemExit, match='無法連線'):
        run_a3.main(['--arm', 'after', '--ref', 'HEAD', '--flag', 'on', '--cases', str(tmp_path),
                     '--runs', '1', '--out', str(tmp_path / 'o'), '--llm'])
