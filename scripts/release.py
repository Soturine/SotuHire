"""Check a release, and publish it only if every check passes.

``python scripts/release.py 2.3.0`` only checks. ``--publish`` tags and publishes the same commit.
``--verify`` downloads what was published and compares it. A check that cannot be made counts as a
failure: no answer from GitHub is not a green build.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "Soturine/SotuHire"
WORKFLOWS = {"CI", "CodeQL", "Docs"}
# On main nothing is skipped on purpose: a job that did not run did not approve anything.
PASSED = {"success", "neutral"}

Run = Callable[..., str]
Check = Callable[["Release"], str]


class NotReady(Exception):
    """Why the release cannot go out."""


def run(*command: str) -> str:
    program = shutil.which(command[0]) or command[0]
    result = subprocess.run(
        [program, *command[1:]],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode:
        reason = (result.stderr or result.stdout).strip().splitlines()[-1:] or ["sem mensagem"]
        raise NotReady(f"`{' '.join(command[:4])}` falhou: {reason[0]}")
    return result.stdout.strip()


class Release:
    def __init__(self, version: str, *, run: Run = run, root: Path = ROOT) -> None:
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise NotReady(f"Versão inválida: {version}")
        self.version, self.tag, self.run, self.root = version, f"v{version}", run, root

    def text(self, path: str) -> str:
        return (self.root / path).read_text(encoding="utf-8")

    def json(self, *command: str) -> object:
        return json.loads(self.run(*command))

    @property
    def commit(self) -> str:
        return self.run("git", "rev-parse", "HEAD")

    @property
    def assets(self) -> list[Path]:
        extension = json.loads(self.text("browser-extension/manifest.json"))["version"]
        return [
            self.root / "dist" / name
            for name in (
                "SotuHire.zip",
                f"sotuhire-extension-v{extension}.zip",
                f"sotuhire-sbom-{self.tag}.cdx.json",
            )
        ]


def clean_and_on_main(release: Release) -> str:
    if release.run("git", "status", "--porcelain"):
        raise NotReady("Há arquivos sem commit.")
    release.run("git", "fetch", "--quiet", "origin", "main", "--tags")
    if (main := release.run("git", "rev-parse", "origin/main")) != release.commit:
        raise NotReady(f"Este commit não é o da main ({main[:7]}).")
    return release.commit[:7]


def tag_is_new(release: Release) -> str:
    if release.run("git", "tag", "--list", release.tag) or release.run(
        "git", "ls-remote", "--tags", "origin", f"refs/tags/{release.tag}"
    ):
        raise NotReady(f"A tag {release.tag} já existe.")
    published = release.json(
        "gh", "release", "list", "--limit", "100", "--json", "tagName", "-R", REPOSITORY
    )
    if any(item["tagName"] == release.tag for item in published):  # type: ignore[union-attr]
        raise NotReady(f"A release {release.tag} já existe.")
    return release.tag


def one_version_everywhere(release: Release) -> str:
    lock = json.loads(release.text("apps/web/package-lock.json"))
    locked = tomllib.loads(release.text("uv.lock"))["package"]
    code = re.search(r'"(\d+\.\d+\.\d+)"', release.text("modules/core/version.py"))
    found = {
        "pyproject.toml": tomllib.loads(release.text("pyproject.toml"))["project"]["version"],
        "uv.lock": next(item["version"] for item in locked if item["name"] == "sotuhire"),
        "modules/core/version.py": code[1] if code else "",
        "apps/web/package.json": json.loads(release.text("apps/web/package.json"))["version"],
        "apps/web/package-lock.json": lock["version"],
        "apps/web/package-lock.json (raiz)": lock["packages"][""]["version"],
    }
    if wrong := {path: value for path, value in found.items() if value != release.version}:
        raise NotReady(f"Versão diferente em: {wrong}")
    return f"{len(found)} lugares"


def notes_are_written(release: Release) -> str:
    notes = release.text(f"docs/releases/{release.tag}.md")
    if len(notes) < 400 or re.search(r"\b(?:TODO|TBD|FIXME)\b", notes):
        raise NotReady("As notas da release estão incompletas.")
    if f"## [{release.version}]" not in release.text("CHANGELOG.md"):
        raise NotReady("O CHANGELOG não tem esta versão.")
    if f"releases/{release.tag}.md" not in release.text("mkdocs.yml"):
        raise NotReady("As notas não estão no menu do site.")
    return f"docs/releases/{release.tag}.md"


def download_links_exist(release: Release) -> str:
    """A link to the ZIP of a version nobody can download yet is a broken first step."""
    linked = set(re.findall(r"archive/refs/tags/(v[\d.]+\d)\.zip", release.text("README.md")))
    published = set(release.run("git", "tag", "--list", "v*").split())
    if missing := linked - published:
        raise NotReady(f"O README aponta para um ZIP que não existe: {sorted(missing)}")
    return "README"


def checks_are_green(release: Release) -> str:
    commit = release.commit
    runs = release.json(
        "gh", "run", "list", "--commit", commit, "--limit", "50", "-R", REPOSITORY,
        "--json", "workflowName,status,conclusion,event,createdAt",
    )  # fmt: skip
    latest: dict[str, dict[str, str]] = {}
    for item in sorted(runs, key=lambda item: item["createdAt"]):  # type: ignore[arg-type,index]
        if item["event"] == "push":
            latest[item["workflowName"]] = item
    if absent := WORKFLOWS - set(latest):
        raise NotReady(f"Não rodou neste commit: {sorted(absent)}")
    if red := {
        name: item["conclusion"] or item["status"]
        for name, item in latest.items()
        if item["status"] != "completed" or item["conclusion"] != "success"
    }:
        raise NotReady(f"Sem aprovação: {red}")
    answer = release.json(
        "gh", "api", f"repos/{REPOSITORY}/commits/{commit}/check-runs?per_page=100"
    )
    jobs = answer["check_runs"]  # type: ignore[index,call-overload]
    if not jobs or answer["total_count"] != len(jobs):  # type: ignore[index,call-overload]
        raise NotReady("A lista de verificações do commit veio incompleta.")
    if red := {job["name"]: job["conclusion"] for job in jobs if job["conclusion"] not in PASSED}:
        raise NotReady(f"Verificações sem aprovação: {red}")
    if not any(job["conclusion"] == "success" for job in jobs):
        raise NotReady("Nenhuma verificação passou de fato neste commit.")
    return f"{len(latest)} fluxos, {len(jobs)} verificações"


def no_open_security_alert(release: Release) -> str:
    alerts = release.json(
        "gh", "api", f"repos/{REPOSITORY}/code-scanning/alerts?state=open&ref=refs/heads/main"
    )
    if alerts:
        raise NotReady(f"{len(alerts)} alerta(s) de segurança do código em aberto.")  # type: ignore[arg-type]
    return "nenhum alerta do CodeQL"


def files_are_rebuilt(release: Release) -> str:
    """Build from this commit, check each file, and write their checksums."""
    package, extension, sbom = release.assets
    package.parent.mkdir(exist_ok=True)
    release.run(
        "git", "archive", "--format=zip", f"--prefix=SotuHire-{release.version}/",
        f"--output={package}", "HEAD",
    )  # fmt: skip
    for command in (
        ("scripts/package_extension.py", "--output", str(extension)),
        ("scripts/verify_extension_package.py", str(extension)),
        ("scripts/build_sbom.py", "--output", str(sbom)),
        ("scripts/verify_sbom.py", str(sbom)),
    ):
        release.run(sys.executable, *command)
    if empty := [path.name for path in release.assets if not path.stat().st_size]:
        raise NotReady(f"Arquivo vazio: {empty}")
    lines = [f"{_sha256(path)}  {path.name}\n" for path in release.assets]
    (package.parent / "SHA256SUMS").write_text("".join(lines), encoding="utf-8", newline="\n")
    return ", ".join(path.name for path in release.assets)


CHECKS: dict[str, Check] = {
    "Commit da main, sem mudanças soltas": clean_and_on_main,
    "Tag e release ainda não existem": tag_is_new,
    "Mesma versão em todos os lugares": one_version_everywhere,
    "Notas e CHANGELOG": notes_are_written,
    "Links de download": download_links_exist,
    "CI, CodeQL e Docs neste commit": checks_are_green,
    "Alertas de segurança": no_open_security_alert,
    "Arquivos gerados e conferidos": files_are_rebuilt,
}


def check(release: Release, checks: dict[str, Check] | None = None) -> bool:
    ready = True
    for name, verify in (CHECKS if checks is None else checks).items():
        try:
            print(f"PASS  {name}: {verify(release)}")
        except Exception as problem:  # whatever happened, this was not verified
            ready = False
            reason = problem if isinstance(problem, NotReady) else repr(problem)
            print(f"FAIL  {name}: {reason}")
    return ready


def publish(release: Release) -> None:
    """Upload as a draft, compare what GitHub kept, and only then show it to people."""
    notes = f"docs/releases/{release.tag}.md"
    files = [str(path) for path in [*release.assets, release.assets[0].parent / "SHA256SUMS"]]
    title = release.text(notes).splitlines()[0].lstrip("# ").strip()
    release.run("git", "tag", "--annotate", release.tag, "--message", title)
    release.run("git", "push", "origin", f"refs/tags/{release.tag}")
    release.run(
        "gh", "release", "create", release.tag, *files, "--draft", "--verify-tag", "-R", REPOSITORY,
        "--title", title, "--notes-file", notes,
    )  # fmt: skip
    verify_published(release)
    release.run("gh", "release", "edit", release.tag, "--draft=false", "--latest", "-R", REPOSITORY)


def verify_published(release: Release) -> str:
    with tempfile.TemporaryDirectory() as folder:
        release.run("gh", "release", "download", release.tag, "--dir", folder, "-R", REPOSITORY)
        sums = (Path(folder) / "SHA256SUMS").read_text(encoding="utf-8").split()
        expected = dict(zip(sums[1::2], sums[::2], strict=True))
        kept = {path.name for path in Path(folder).iterdir()} - {"SHA256SUMS"}
        if kept != set(expected) or len(expected) != len(release.assets):
            raise NotReady(f"Os arquivos publicados não são os esperados: {sorted(kept)}")
        for name, digest in expected.items():
            if _sha256(Path(folder) / name) != digest:
                raise NotReady(f"{name} foi publicado diferente do que foi conferido.")
        here = {path.name: _sha256(path) for path in release.assets if path.exists()}
        for name, digest in here.items():
            if expected.get(name) != digest:
                raise NotReady(f"{name} publicado não é o que está neste computador.")
    compared = "e aos deste computador" if len(here) == len(expected) else "(sem cópia local)"
    return f"{len(expected)} arquivos iguais ao SHA256SUMS {compared}"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--publish", action="store_true", help="publica se tudo passar")
    action.add_argument("--verify", action="store_true", help="confere o que já foi publicado")
    options = parser.parse_args(argv)
    try:
        release = Release(options.version)
        if options.verify:
            print(f"PASS  Publicado: {verify_published(release)}")
            return 0
        if not check(release):
            print("\nNada foi publicado.")
            return 1
        if options.publish:
            publish(release)
            print(f"\n{release.tag} publicada.")
        return 0
    except (NotReady, OSError, ValueError, KeyError) as problem:
        print(f"\nParou: {problem}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
