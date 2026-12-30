"""Start SotuHire on this computer: ``python start.py``.

The first run creates ``.venv``, installs what is missing and builds the pages; later runs only
start them. Needs Python 3.11+ and Node.js 22+ and uses nothing outside the standard library, so it
runs before anything is installed. Every service listens on 127.0.0.1 only. Ctrl+C stops them all.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "apps" / "web"
VENV = ROOT / ".venv"
LOGS = ROOT / ".sotuhire" / "logs"
PAGE = "http://localhost:5173"
MIN_PYTHON = (3, 11)
MIN_NODE = 22


class CannotStart(Exception):
    """Something the person has to solve, said in their words."""


def main(argv: list[str] | None = None) -> int:
    options = _options(argv)
    running: list[tuple[str, subprocess.Popen]] = []
    # Closing the window or ending the task must not leave the services holding the ports.
    for name in ("SIGTERM", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), signal.default_int_handler)
    try:
        _check_tools(web=not options.api_only)
        wanted = _services(options)
        for name, port, _, _ in wanted:
            if _port_in_use(port):
                raise CannotStart(
                    f"A porta {port} ({name}) já está em uso. O SotuHire pode já estar aberto em "
                    f"{PAGE}; se não estiver, feche o programa que usa essa porta."
                )
        python = _prepare_python(install=not options.skip_install)
        if not options.api_only:
            _prepare_web(install=not options.skip_install, build=not options.dev)
        code = secrets.token_urlsafe(32)
        environment = {**os.environ, "SOTUHIRE_PAIRING_BOOTSTRAP": code, "PYTHONUTF8": "1"}
        for name, port, command, folder in wanted:
            command = [str(python) if part == "{python}" else part for part in command]
            running.append((name, _start(name, command, folder, environment)))
            _wait(name, port, running[-1][1])
        # The code is single use and pairs this browser with the API, so it goes only to the person.
        link = f"{PAGE}/#sotuhire-pairing={code}"
        print(f"\nSotuHire aberto em {PAGE}")
        if options.no_browser and not options.api_only:
            print(f"Para entrar pela primeira vez, abra: {link}")
        elif not options.api_only and not options.web_only:
            webbrowser.open(link)
        elif not options.api_only:
            webbrowser.open(PAGE)
        print("Deixe esta janela aberta. Para fechar o SotuHire, pressione Ctrl+C.")
        while all(process.poll() is None for _, process in running):
            time.sleep(1)
        stopped = next(name for name, process in running if process.poll() is not None)
        raise CannotStart(f"{stopped} parou. O motivo está em {_log(stopped)}.")
    except CannotStart as problem:
        print(f"\nNão consegui abrir o SotuHire.\n{problem}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nSotuHire fechado. Seus dados continuam neste computador.")
        return 0
    finally:
        for _, process in reversed(running):
            _stop(process)


def _options(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Abre o SotuHire neste computador.")
    parser.add_argument("--no-browser", action="store_true", help="não abre o navegador")
    parser.add_argument("--no-companion", action="store_true", help="sem a ponte da extensão")
    parser.add_argument("--skip-install", action="store_true", help="não instala nem atualiza nada")
    parser.add_argument("--dev", action="store_true", help="páginas em modo de desenvolvimento")
    only = parser.add_mutually_exclusive_group()
    only.add_argument("--api-only", action="store_true", help="só a API")
    only.add_argument("--web-only", action="store_true", help="só as páginas")
    return parser.parse_args(argv)


def _services(options: argparse.Namespace) -> list[tuple[str, int, list[str], Path]]:
    vite = [shutil.which("node") or "node", str(WEB / "node_modules/vite/bin/vite.js")]
    vite += [] if options.dev else ["preview"]
    vite += ["--host", "127.0.0.1", "--port", "5173", "--strictPort"]
    services = []
    if not options.web_only:
        services.append(("API", 8787, ["{python}", "scripts/run_api.py"], ROOT))
        if not options.no_companion:
            companion = ["{python}", "-m", "modules.local_api.server"]
            services.append(("Extensão", 8765, companion, ROOT))
    if not options.api_only:
        services.append(("Páginas", 5173, vite, WEB))
    return services


def _check_tools(*, web: bool) -> None:
    if sys.version_info < MIN_PYTHON:
        raise CannotStart("É preciso Python 3.11 ou mais novo: https://www.python.org/downloads/")
    if not web:
        return
    node = shutil.which("node")
    if not node or not shutil.which("npm"):
        raise CannotStart("Falta o Node.js 22 ou mais novo: https://nodejs.org/")
    version = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    if int(version.lstrip("v").partition(".")[0] or 0) < MIN_NODE:
        raise CannotStart(f"O Node.js instalado é o {version}. Atualize para o 22 ou mais novo.")


def _prepare_python(*, install: bool) -> Path:
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not install:
        return python if python.exists() else Path(sys.executable)
    if not python.exists():
        print("Criando o ambiente Python em .venv (só na primeira vez)...")
        _run([sys.executable, "-m", "venv", str(VENV)], ROOT, "criar o ambiente Python")
    needed = hashlib.sha256((ROOT / "pyproject.toml").read_bytes()).hexdigest()
    done = VENV / ".sotuhire-installed"
    if not done.exists() or done.read_text(encoding="utf-8") != needed:
        print("Instalando o SotuHire. Pode levar alguns minutos...")
        command = [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check"]
        _run([*command, "-e", "."], ROOT, "instalar as dependências Python")
        done.write_text(needed, encoding="utf-8")
    return python


def _prepare_web(*, install: bool, build: bool) -> None:
    npm = shutil.which("npm") or "npm"
    installed = WEB / "node_modules" / ".package-lock.json"
    lock = WEB / "package-lock.json"
    if install and (not installed.exists() or installed.stat().st_mtime < lock.stat().st_mtime):
        print("Instalando as páginas...")
        _run([npm, "ci", "--no-audit", "--no-fund"], WEB, "instalar as páginas")
        installed.touch()
    if build and _older_than_sources(WEB / "dist" / "index.html"):
        print("Preparando as páginas...")
        _run([npm, "run", "build"], WEB, "preparar as páginas")


def _older_than_sources(page: Path) -> bool:
    if not page.exists():
        return True
    made = page.stat().st_mtime
    sources = [WEB / "index.html", WEB / "package-lock.json", *(WEB / "src").rglob("*")]
    return any(path.stat().st_mtime > made for path in sources if path.is_file())


def _run(command: list[str], folder: Path, purpose: str) -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    log = _log("instalação")
    with log.open("a", encoding="utf-8") as output:
        result = subprocess.run(command, cwd=folder, stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        raise CannotStart(f"Não deu para {purpose}. O motivo está em {log}.")


def _log(name: str) -> Path:
    return LOGS / f"{name.lower()}.log"


def _start(name: str, command: list[str], folder: Path, environment: dict) -> subprocess.Popen:
    LOGS.mkdir(parents=True, exist_ok=True)
    with _log(name).open("w", encoding="utf-8") as output:
        # Its own group: Ctrl+C reaches this script first, and it closes the services in order.
        flags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
        return subprocess.Popen(
            command,
            cwd=folder,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            creationflags=flags,
            start_new_session=sys.platform != "win32",
        )


def _wait(name: str, port: int, process: subprocess.Popen, seconds: int = 120) -> None:
    path = {8787: "/api/v1/health", 8765: "/health"}.get(port, "/")
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if process.poll() is not None:
            break
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=2):
                return
        except urllib.error.HTTPError:
            return  # it answered
        except OSError:
            time.sleep(0.3)
    raise CannotStart(f"{name} não abriu. O motivo está em {_log(name)}.")


def _stop(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()


def _port_in_use(port: int) -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.3)
        return probe.connect_ex(("127.0.0.1", port)) == 0


if __name__ == "__main__":
    raise SystemExit(main())
