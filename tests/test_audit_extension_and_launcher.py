"""Defects the 2026-12 independent audit reproduced around the extension, pairing and launcher."""

from __future__ import annotations

import json
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, cast

import pytest
import start
from apps.api.config import ApiSettings
from apps.api.main import create_app
from apps.api.schemas.settings import AiSettingsTestRequest
from apps.api.services import ai_settings
from fastapi.testclient import TestClient
from modules.local_api import LocalCompanionApp
from modules.security import LocalAuthManager, PairingError
from packaging.markers import Marker
from packaging.requirements import Requirement
from scripts import run_real_api_e2e

TOKEN = "companion-test-token"
ORIGIN = "http://127.0.0.1:5173"


def _node(script: str) -> dict[str, Any]:
    run = subprocess.run(
        ["node", "-e", script], check=True, capture_output=True, text=True, encoding="utf-8"
    )
    return json.loads(run.stdout)


@pytest.fixture
def companion(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> LocalCompanionApp:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    return LocalCompanionApp(token=TOKEN)


def _post(app: LocalCompanionApp, path: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    status, payload = app.handle("POST", path, body=json.dumps(body).encode(), token=TOKEN)
    return status, cast(dict[str, Any], payload)


@pytest.mark.parametrize(
    ("path", "body"),
    [
        (
            "/capture/repo-analysis",
            {
                "url": "https://example.test/p",
                "page_type": "project",
                "files_sampled": [f"src/{n}.py" for n in range(150)],
            },
        ),
        (
            "/capture/job",
            {
                "url": "https://jobs.example/1",
                "job_title": "Analista",
                "structured_data": {"applicantLocationRequirements": [{"name": "x"}] * 120},
            },
        ),
        (
            "/capture/applications",
            {
                "applications": [
                    {"url": f"https://jobs.example/{n}", "job_title": f"Vaga {n}"}
                    for n in range(130)
                ]
            },
        ),
    ],
)
def test_a_long_but_valid_capture_is_accepted(
    companion: LocalCompanionApp, path: str, body: dict[str, Any]
) -> None:
    status, payload = _post(companion, path, body)
    assert status == 200, payload


def test_a_refused_field_is_named_without_quoting_it(companion: LocalCompanionApp) -> None:
    body = {"url": "https://jobs.example/1", "job_title": "segredo" * 100}
    status, payload = _post(companion, "/capture/job", body)

    assert status == 422
    assert payload["message"] == (
        "A página trouxe dados que o SotuHire não aceita (job_title). Nada foi salvo."
    )


def test_a_send_never_undoes_what_the_person_did_meanwhile() -> None:
    result = _node(
        """
        require('./browser-extension/queue_runtime.js');
        const { upsert, retry, settle } = SotuHireQueue;
        const item = (n, text = '') => ({
          path: '/capture/job',
          body: { url: `https://jobs.example/${n}`, job_title: `Vaga ${n}`, description: text },
          label: 'Vaga',
        });
        const tried = [1, 2, 3, 4].reduce((items, n) => upsert(items, item(n)), []);
        (async () => {
          const { remaining } = await retry(tried, async (_path, { url }) => {
            if (/[23]$/.test(url)) throw new Error('recusada');
          });
          // Meanwhile: 3 was discarded, 4 was captured again with more text, 5 is new.
          let now = tried.filter((stored) => !/3$/.test(stored.body.url));
          now = upsert(upsert(now, item(4, 'mais texto')), item(5));
          const kept = settle(now, tried, remaining);
          process.stdout.write(JSON.stringify({
            urls: kept.map(({ body }) => body.url.slice(-1)).sort(),
            reason: kept.find(({ body }) => /2$/.test(body.url)).last_error,
          }));
        })();
        """
    )
    assert result == {"urls": ["2", "4", "5"], "reason": "recusada"}


def test_one_slow_capture_does_not_hold_the_others() -> None:
    result = _node(
        """
        require('./browser-extension/queue_runtime.js');
        const { upsert, retry } = SotuHireQueue;
        const queue = (total) => Array.from({ length: total }, (_, n) => n).reduce(
          (items, n) => upsert(items, {
            path: '/capture/job', body: { url: `https://jobs.example/${n}` }, label: 'Vaga',
          }), []);
        const slow = (pattern) => async (_path, { url }) => {
          if (pattern.test(url)) throw Object.assign(new Error('demorou'), { code: 'timeout' });
        };
        (async () => {
          const one = await retry(queue(3), slow(/0$/));
          let knocks = 0;
          const stuck = await retry(queue(9), async (path, body) => {
            knocks += 1;
            await slow(/./)(path, body);
          });
          process.stdout.write(JSON.stringify({
            sent: one.sent, attempts: one.remaining.map((item) => item.retry_count),
            unreachable: [one.unreachable, stuck.unreachable], knocks,
          }));
        })();
        """
    )
    assert result == {
        "sent": 2,
        "attempts": [1],
        "unreachable": ["", "timeout"],
        "knocks": 2,
    }


def test_the_launcher_code_pairs_one_window_only() -> None:
    auth = LocalAuthManager(
        installation_token="x" * 40, pairing_bootstrap="code", bootstrap_single_use=True
    )

    def begin() -> Any:
        return auth.start_pairing(origin=ORIGIN, client_kind="web", bootstrap_proof="code")

    def finish(challenge: Any) -> Any:
        return auth.complete_pairing(
            challenge_id=challenge.challenge_id,
            proof=challenge.proof,
            origin=ORIGIN,
            client_kind="web",
        )

    first, together = begin(), begin()
    assert auth.authenticate_session(finish(first).session_token, origin=ORIGIN)
    with pytest.raises(PairingError):
        finish(together)
    with pytest.raises(PairingError):
        begin()


def test_whoever_has_no_session_cannot_lock_the_person_out(tmp_path: Path) -> None:
    client = TestClient(
        create_app(
            ApiSettings(
                installation_token=TOKEN,
                auth_path=tmp_path / "auth.json",
                rate_limit_requests=3,
            )
        ),
        base_url="http://127.0.0.1",
    )
    path = "/api/v1/security/status"

    refused = [client.get(path).status_code for _ in range(5)]
    mine = [client.get(path, headers={"X-SotuHire-Token": TOKEN}).status_code for _ in range(4)]

    assert refused == [401, 401, 401, 429, 429]
    assert mine == [200, 200, 200, 429]


def test_a_missing_package_is_not_blamed_on_the_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(ai_settings, "_installed", lambda _: False)

    result = ai_settings.AiSettingsStore.from_env().test(
        AiSettingsTestRequest(provider="gemini", api_key="fake-key-for-test")
    )

    assert not result.success
    assert "instalar o pacote" in result.message


def test_the_launcher_installs_the_tested_versions() -> None:
    lines = start._tested_versions(start.ROOT / "uv.lock").splitlines()
    pins = [Requirement(line) for line in lines]
    here = [pin.name for pin in pins if pin.marker is None or Marker(str(pin.marker)).evaluate()]

    assert {"fastapi", "pydantic", "google-genai", "anthropic"} <= set(here)
    assert len(here) == len(set(here)), "one version of each package on this computer"
    assert "sotuhire" not in {pin.name for pin in pins}


def test_a_port_taken_only_on_ipv6_is_seen() -> None:
    try:
        taken = socket.create_server(("::1", 0), family=socket.AF_INET6)
    except OSError:
        pytest.skip("no IPv6 here")
    with taken:
        assert start._port_in_use(taken.getsockname()[1])


@pytest.mark.skipif(sys.platform != "win32", reason="a signal does this elsewhere")
def test_ending_the_launcher_ends_its_services() -> None:
    script = (
        "import subprocess, sys, time, start;"
        "service = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']);"
        "start._close_with_this_program()(service);"
        "print(service.pid, flush=True); time.sleep(60)"
    )
    launcher = subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE, text=True)
    assert launcher.stdout is not None
    pid = launcher.stdout.readline().strip()
    launcher.kill()  # what the Task Manager does: no cleanup of ours runs
    launcher.wait()

    def alive() -> bool:
        listed = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, errors="replace"
        )
        return pid in listed.stdout.split()

    deadline = time.monotonic() + 10
    while alive() and time.monotonic() < deadline:
        time.sleep(0.2)
    assert not alive()


def test_no_journey_found_is_a_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(run_real_api_e2e, "WEB", tmp_path)
    monkeypatch.setattr(run_real_api_e2e.shutil, "which", lambda _: "npx")
    monkeypatch.setattr(sys, "argv", ["run_real_api_e2e.py"])
    assert run_real_api_e2e.main() == 1


@pytest.mark.skipif(sys.platform == "win32", reason="closing a terminal is SIGHUP only on POSIX")
def test_closing_the_terminal_ends_the_services() -> None:
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    script = (
        "import sys, start; from pathlib import Path;"
        "start._check_tools = lambda **_: None;"
        "start._prepare_python = lambda **_: sys.executable;"
        f"start._services = lambda _: [('API', {port}, ['{{python}}', '-m', 'http.server',"
        f" '{port}', '--bind', '127.0.0.1'], Path('docs'))];"
        "sys.exit(start.main(['--api-only', '--no-browser']))"
    )
    launcher = subprocess.Popen(
        [sys.executable, "-u", "-c", script], stdout=subprocess.PIPE, text=True
    )
    assert launcher.stdout is not None
    assert any("Ctrl+C" in line for line in launcher.stdout)
    launcher.send_signal(signal.Signals["SIGHUP"])
    assert launcher.wait(timeout=20) == 0
    with socket.socket() as again:
        assert again.connect_ex(("127.0.0.1", port)) != 0
