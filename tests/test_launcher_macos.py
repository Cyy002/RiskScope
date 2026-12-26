"""Static checks for the macOS one-click launcher (Start_RiskScope.command).

Final-version fix (2026-12-26, found by a first-run simulation with an empty HOME on
a real Mac): Podman 6 creates libkrun VMs by default on Apple Silicon and krunkit
aborted on start ("krunkit was terminated by signal: abort trap"). The launcher now
creates a first VM with Apple Virtualization (applehv) and, if an existing libkrun VM
cannot start, builds an applehv VM and makes it the default connection.
"""
import subprocess
from pathlib import Path

LAUNCHER = Path(__file__).resolve().parents[1] / 'Start_RiskScope.command'


def test_launcher_is_valid_bash():
    assert subprocess.run(['bash', '-n', str(LAUNCHER)]).returncode == 0


def test_first_vm_is_created_with_applehv():
    text = LAUNCHER.read_text(encoding='utf-8')
    assert 'CONTAINERS_MACHINE_PROVIDER=applehv podman machine init ||' in text


def test_krunkit_start_failure_falls_back_to_an_applehv_vm():
    text = LAUNCHER.read_text(encoding='utf-8')
    assert 'grep -q krunkit' in text
    assert 'CONTAINERS_MACHINE_PROVIDER=applehv podman machine init "${FB}"' in text
    assert 'podman system connection default "${FB}"' in text


def test_deploy_script_offers_the_container_test_command():
    script = LAUNCHER.parent / 'deploy' / 'riskscope.sh'
    assert subprocess.run(['bash', '-n', str(script)]).returncode == 0
    text = script.read_text(encoding='utf-8')
    assert ' test) ' in text and 'docker.io/library/python:3.12-slim' in text
    assert '-v "$PWD":/src:ro' in text  # checkout is mounted read-only
