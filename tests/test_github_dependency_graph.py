import json
import time
from pathlib import Path

from modules.github_analyzer.dependency_graph import build_dependency_graph
from modules.github_analyzer.repository_models import SelectedRepositoryFile


def test_dependency_graph_detects_python_import_edges() -> None:
    files = [
        SelectedRepositoryFile.model_validate(item)
        for item in json.loads(
            Path("tests/fixtures/github_repos/selected_files.json").read_text(encoding="utf-8")
        )
    ]

    graph = build_dependency_graph(files)

    assert ("modules/api.py", "modules/service.py") in graph.import_edges
    assert "modules/service.py" in graph.central_files


def test_dependency_graph_detects_javascript_import_edges() -> None:
    files = [
        SelectedRepositoryFile(
            path="src/index.ts",
            content="import { client } from './api/client';\nconst fs = require('fs');",
            reason_selected="source",
            language_hint="TypeScript",
            fetched=True,
        ),
        SelectedRepositoryFile(
            path="src/api/client.ts",
            content="export const client = {};",
            reason_selected="source",
            language_hint="TypeScript",
            fetched=True,
        ),
    ]

    graph = build_dependency_graph(files)

    assert ("src/index.ts", "src/api/client.ts") in graph.import_edges


def test_files_full_of_blank_lines_are_read_quickly() -> None:
    files = [
        SelectedRepositoryFile(
            path=f"src/m{index}.py",
            content="    import json" + "\n" * 11_900 + "x = 1",
            reason_selected="source",
            language_hint="Python",
            fetched=True,
        )
        for index in range(10)
    ]

    started = time.perf_counter()
    graph = build_dependency_graph(files)

    # Each blank line used to restart the search over all the following ones: 8 seconds.
    assert time.perf_counter() - started < 1
    assert ("src/m0.py", "json") in graph.import_edges
