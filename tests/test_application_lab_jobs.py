from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from modules.storage.snapshots import JobSnapshot, SnapshotStore
from tests.api_test_helpers import authenticated_test_client


def test_saved_vacancies_are_listed_once_by_name_without_their_text(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("SOTUHIRE_DATA_DIR", str(tmp_path))
    store = SnapshotStore(tmp_path / "sotuhire.db")
    start = datetime(2026, 12, 1, tzinfo=UTC)

    def save(opportunity: str, title: str, day: int, text: str) -> JobSnapshot:
        return store.create_job(
            JobSnapshot(
                opportunity_id=opportunity,
                title=title,
                organization="Empresa Fictícia",
                description=text,
                raw_text=text,
                source_url=f"https://vagas.example.com/{opportunity}?utm_source=x",
                captured_at=start + timedelta(days=day),
            )
        )

    first = save("a", "Analista", 0, "texto privado 1")
    latest = save("a", "Analista", 3, "texto privado 2")
    other = save("b", "Pessoa Desenvolvedora", 1, "outro texto")

    client = authenticated_test_client()
    response = client.get("/api/v1/application-lab/jobs")
    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert [item["job_snapshot_id"] for item in items] == [latest.snapshot_id, other.snapshot_id]
    assert items[0]["source_domain"] == "vagas.example.com"
    assert "texto" not in response.text

    # A preparation tied to an older version still shows which vacancy it is.
    linked = client.get(f"/api/v1/application-lab/jobs?selected={first.snapshot_id}").json()
    assert linked["data"]["items"][0]["job_snapshot_id"] == first.snapshot_id
    unknown = client.get("/api/v1/application-lab/jobs?selected=nope").json()
    assert len(unknown["data"]["items"]) == 2
