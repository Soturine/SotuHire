"""Run the browser journeys that need a real Local API, each over its own empty data dir.

The other E2E specs use the sample data of the web app, so a wrong contract between the screen, the
API and SQLite passes there. These journeys save, reload and read again. Nothing here touches the
data of the person who runs it: the API gets a temporary directory, and the script refuses to start
when something already answers on the port.

    python scripts/run_real_api_e2e.py [spec name ...]
"""

from __future__ import annotations

import argparse
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps" / "web"
PORT = 8787


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the browser journeys against a real API.")
    parser.add_argument("specs", nargs="*", help="spec names; every real-api-* spec by default")
    chosen = parser.parse_args().specs
    npx = shutil.which("npx")
    if npx is None:
        print("npx não encontrado: instale o Node.js 22.")
        return 2
    specs = chosen or sorted(path.name for path in WEB.glob("tests/e2e/real-api-*.spec.ts"))
    if not specs:
        print("Nenhuma jornada encontrada em apps/web/tests/e2e/real-api-*.spec.ts.")
        return 1
    failed = [spec for spec in specs if _journey(npx, spec)]
    print("Jornadas com a API real: " + ("falharam " + ", ".join(failed) if failed else "OK"))
    return 1 if failed else 0


def _journey(npx: str, spec: str) -> int:
    if _answers():
        print(f"A porta {PORT} já está em uso. Feche o SotuHire antes de rodar este teste.")
        return 1
    bootstrap = secrets.token_urlsafe(32)
    with tempfile.TemporaryDirectory(prefix="sotuhire-e2e-", ignore_cleanup_errors=True) as data:
        api = subprocess.Popen(
            [sys.executable, str(ROOT / "scripts" / "run_api.py")],
            cwd=ROOT,
            env={
                **os.environ,
                "SOTUHIRE_DATA_DIR": data,
                "SOTUHIRE_PAIRING_BOOTSTRAP": bootstrap,
            },
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            _wait(api)
            return subprocess.run(
                [npx, "playwright", "test", "--project=chromium", "--workers=1", spec],
                cwd=WEB,
                env={**os.environ, "REAL_API_BOOTSTRAP": bootstrap},
                check=False,
            ).returncode
        finally:
            api.terminate()
            api.wait(timeout=20)
            # In a Windows venv the API is a child of the process ended here, and closes just after.
            for _ in range(100):
                if not _answers():
                    break
                time.sleep(0.1)


def _answers() -> bool:
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", PORT)) == 0


def _wait(api: subprocess.Popen[bytes]) -> None:
    for _ in range(120):
        if api.poll() is not None:
            raise RuntimeError("A API local fechou antes de responder.")
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/v1/health", timeout=2).close()
            return
        except urllib.error.HTTPError:
            return
        except OSError:
            time.sleep(0.5)
    raise RuntimeError("A API local não respondeu em 60 segundos.")


if __name__ == "__main__":
    raise SystemExit(main())
