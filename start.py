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
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "apps" / "web"
VENV = ROOT / ".venv"
LOGS = ROOT / ".sotuhire" / "logs"
# Never "localhost": to a browser it is another site, with another session and other choices, and it
# may be answered by another program that listens only on ::1.
PAGE = "http://127.0.0.1:5173"
MIN_PYTHON = (3, 11)
MIN_NODE = 22


class CannotStart(Exception):
    """Something the person has to solve, said in their words."""


def main(argv: list[str] | None = None) -> int:
    options = _options(argv)
    running: list[tuple[str, subprocess.Popen]] = []
    # Closing the window or ending the task must not leave the services holding the ports.
    for name in ("SIGTERM", "SIGBREAK", "SIGHUP"):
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
        python = _prepare_python(install=not options.skip_install, ocr=options.ocr)
        if not options.api_only:
            _prepare_web(install=not options.skip_install, build=not options.dev)
        code = secrets.token_urlsafe(32)
        environment = {
            **os.environ,
            "SOTUHIRE_PAIRING_BOOTSTRAP": code,
            "SOTUHIRE_PAIRING_SINGLE_USE": "1",
            "PYTHONUTF8": "1",
        }
        job = _close_with_this_program()
        for name, port, command, folder in wanted:
            command = [str(python) if part == "{python}" else part for part in command]
            running.append((name, _start(name, command, folder, environment)))
            job(running[-1][1])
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
    parser.add_argument(
        "--ocr", action="store_true", help="instala o leitor de imagens (cerca de 300 MB), uma vez"
    )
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


def _prepare_python(*, install: bool, ocr: bool = False) -> Path:
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not install:
        return python if python.exists() else Path(sys.executable)
    if not python.exists():
        print("Criando o ambiente Python em .venv (só na primeira vez)...")
        _run([sys.executable, "-m", "venv", str(VENV)], ROOT, "criar o ambiente Python")
    lock = ROOT / "uv.lock"
    needed = hashlib.sha256((ROOT / "pyproject.toml").read_bytes() + lock.read_bytes()).hexdigest()
    done = VENV / ".sotuhire-installed"
    # Asked for once, the image reader is kept in the next updates.
    ocr = ocr or _read(done).endswith(" ocr")
    needed += " ocr" if ocr else ""
    if _read(done) != needed:
        if not _has_pip(python):
            # Closing the window while .venv was being made leaves it without pip for ever.
            print("O ambiente Python ficou pela metade. Criando de novo...")
            _run([sys.executable, "-m", "venv", "--clear", str(VENV)], ROOT, "refazer o ambiente")
        print("Instalando o SotuHire. Pode levar alguns minutos...")
        tested = VENV / "sotuhire-versions.txt"
        tested.write_text(_tested_versions(lock), encoding="utf-8")
        command = [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check"]
        command += ["--constraint", str(tested), "--editable", ".[ai,ocr]" if ocr else ".[ai]"]
        _run(command, ROOT, "instalar as dependências Python")
        done.write_text(needed, encoding="utf-8")
    return python


def _has_pip(python: Path) -> bool:
    try:
        found = subprocess.run([str(python), "-m", "pip", "--version"], capture_output=True)
    except OSError:
        return False
    return found.returncode == 0


def _tested_versions(lock: Path) -> str:
    """The versions SotuHire was tested with, as pip reads them."""
    import tomllib  # here because Python 3.10 lacks it, and must still be told to update

    lines = []
    for package in tomllib.loads(lock.read_text(encoding="utf-8"))["package"]:
        if "registry" not in package["source"]:
            continue  # SotuHire itself
        pin = f"{package['name']}=={package['version']}"
        # The same package may have one version per Python or system: each says where it applies.
        lines += [f"{pin} ; {where}" for where in package.get("resolution-markers", [])] or [pin]
    return "\n".join(lines) + "\n"


def _prepare_web(*, install: bool, build: bool) -> None:
    npm = shutil.which("npm") or "npm"
    # Each mark is written only after its step ends, so an interrupted one runs again.
    installed = WEB / "node_modules" / ".sotuhire-installed"
    locked = _fingerprint([WEB / "package-lock.json"])
    if install and _read(installed) != locked:
        print("Instalando as páginas...")
        _run([npm, "ci", "--no-audit", "--no-fund"], WEB, "instalar as páginas")
        installed.write_text(locked, encoding="utf-8")
    built = WEB / "dist" / ".sotuhire-built"
    if build and _read(built) != _fingerprint(_page_sources()):
        print("Preparando as páginas...")
        built.unlink(missing_ok=True)
        _run([npm, "run", "build"], WEB, "preparar as páginas")
        built.write_text(_fingerprint(_page_sources()), encoding="utf-8")


def _page_sources() -> list[Path]:
    made_here = {"dist", "node_modules", "test-results", "playwright-report", "tests", ".tanstack"}
    return [
        path
        for entry in WEB.iterdir()
        if entry.name not in made_here
        for path in (entry.rglob("*") if entry.is_dir() else [entry])
        if path.is_file()
    ]


def _fingerprint(files: list[Path]) -> str:
    """What the files say, not when they were written: a ZIP brings the dates of its release."""
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(f"{path.relative_to(WEB).as_posix()}\0".encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def _read(mark: Path) -> str:
    return mark.read_text(encoding="utf-8") if mark.is_file() else ""


def _run(command: list[str], folder: Path, purpose: str) -> None:
    LOGS.mkdir(parents=True, exist_ok=True)
    log = _log("instalação")
    # Set to anything, even 0, it makes pip expect build tools that a new .venv does not have.
    environment = {k: v for k, v in os.environ.items() if k.upper() != "PIP_NO_BUILD_ISOLATION"}
    with log.open("a", encoding="utf-8") as output:
        result = subprocess.run(
            command, cwd=folder, env=environment, stdout=output, stderr=subprocess.STDOUT
        )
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


def _close_with_this_program() -> Callable[[subprocess.Popen], object]:
    """On Windows, ending this program in the Task Manager runs no cleanup: the system does it."""
    if sys.platform != "win32":
        return lambda _: None
    import ctypes
    from ctypes import wintypes

    class Limits(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [
            ("times", ctypes.c_int64 * 2),
            ("flags", wintypes.DWORD),
            ("sizes", ctypes.c_size_t * 2),
            ("processes", wintypes.DWORD),
            ("affinity", ctypes.c_size_t),
            ("priority", wintypes.DWORD * 2),
            ("io", ctypes.c_uint64 * 6),
            ("memory", ctypes.c_size_t * 4),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    group = kernel.CreateJobObjectW(None, None)
    limits = Limits(flags=0x2000)  # end every process of the group when its last handle closes
    kernel.SetInformationJobObject(group, 9, ctypes.byref(limits), ctypes.sizeof(limits))
    return lambda process: kernel.AssignProcessToJobObject(
        group,
        int(process._handle),  # pyright: ignore[reportAttributeAccessIssue]
    )


def _port_in_use(port: int) -> bool:
    for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        try:
            with socket.socket(family) as probe:
                probe.settimeout(0.3)
                if probe.connect_ex((address, port)) == 0:
                    return True
        except OSError:  # this computer has no IPv6
            continue
    return False


if __name__ == "__main__":
    raise SystemExit(main())
