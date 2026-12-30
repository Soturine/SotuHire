from pathlib import Path


def test_the_github_panel_shows_the_whole_report_and_only_actions_that_differ():
    script = Path("browser-extension/github_injected.js").read_text(encoding="utf-8")

    for expected in (
        "overall_score",
        'dataset: { setting: "deepProjectAnalysis" }',
        "Pontos fortes",
        "Pontos fracos",
        "Inconsistências",
        "O que melhorar primeiro",
        "Frases para o currículo",
        "Prompt {0}, versão {1}.",
        'role: "dialog"',
        'event.key === "Escape"',
    ):
        assert expected in script

    # Report text comes from GitHub and from AI: it is written as text, never as markup.
    assert script.count("innerHTML") == 1
    assert "innerHTML: MARK" in script
    # One call to SotuHire, one button: it used to be offered under five names.
    assert script.count('"/capture/repo-analysis"') == 1
    for removed in ("Comparar com vaga", "Enviar para memoria", "Enviar para perfil"):
        assert removed not in script

    assert 'className = "report loading"' in script
    assert 'className = "report error"' in script
