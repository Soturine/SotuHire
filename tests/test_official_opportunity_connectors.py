from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest
from modules.scraping.connectors.greenhouse import GreenhouseConnector
from modules.scraping.connectors.job_posting import parse_job_postings
from modules.scraping.connectors.lever import LeverConnector
from modules.scraping.connectors.rss_feed import RssFeedConnector, parse_feed_candidates
from modules.scraping.schemas import FetchResult, ScrapingSource


class FixtureClient:
    def __init__(self, payload: object) -> None:
        self.payload = payload
        self.urls: list[str] = []

    def fetch(self, url: str, *, delay_seconds: float = 2.0) -> FetchResult:
        del delay_seconds
        self.urls.append(url)
        return FetchResult(
            url=url,
            status_code=200,
            text=json.dumps(self.payload),
            collected_at=datetime(2026, 8, 1, tzinfo=UTC),
        )


def test_greenhouse_uses_public_listing_and_never_apply_endpoint() -> None:
    client = FixtureClient(
        {
            "meta": {"name": "Empresa Ficticia"},
            "jobs": [
                {
                    "id": 123,
                    "title": "Engenheira de Dados",
                    "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/123",
                    "location": {"name": "Remote - Brazil"},
                    "content": "<p>Python</p><script>secret()</script>",
                    "updated_at": "2026-08-01T12:00:00Z",
                    "metadata": [{"name": "Employment Type", "value": "Full-time"}],
                }
            ],
        }
    )
    source = ScrapingSource(
        name="Empresa Ficticia",
        type="greenhouse",
        url="https://job-boards.greenhouse.io/acme",
    )

    candidates = GreenhouseConnector(client).collect_candidates(source)

    assert client.urls == ["https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true"]
    assert candidates[0].external_id == "123"
    assert candidates[0].employment_type == "Full-time"
    assert "secret" not in candidates[0].description
    assert all("/apply" not in url for url in client.urls)


def test_lever_uses_public_postings_list_and_preserves_metadata() -> None:
    client = FixtureClient(
        [
            {
                "id": "lever-123",
                "text": "Analista Ficticia",
                "hostedUrl": "https://jobs.lever.co/acme/lever-123",
                "descriptionPlain": "SQL e qualidade.",
                "createdAt": 1785585600000,
                "workplaceType": "remote",
                "categories": {
                    "location": "Brasil",
                    "commitment": "Full-time",
                    "team": "Dados",
                },
            }
        ]
    )
    source = ScrapingSource(
        name="Empresa Ficticia",
        type="lever",
        url="https://jobs.lever.co/acme",
    )

    candidates = LeverConnector(client).collect_candidates(source)

    assert client.urls == ["https://api.lever.co/v0/postings/acme?mode=json"]
    assert candidates[0].source_kind == "lever"
    assert candidates[0].remote is True
    assert candidates[0].structured_data["team"] == "Dados"


def test_jobposting_supports_graph_arrays_nested_data_and_sanitizes_description() -> None:
    html = """
    <html><script type="application/ld+json">
    {"@context":"https://schema.org","@graph":[
      {"@type":"Organization","name":"Empresa Ficticia"},
      {"nested":{"@type":"JobPosting","identifier":{"value":"job-42"},
       "title":"Pessoa Engenheira","description":"<p>Python</p><img src=x onerror=bad()>",
       "datePosted":"2026-08-01","validThrough":"2026-09-01T23:59:00-03:00",
       "employmentType":["FULL_TIME"],
       "hiringOrganization":{"name":"Empresa Ficticia"},
       "jobLocation":{"address":{"addressLocality":"Recife","addressRegion":"PE","addressCountry":"BR"}},
       "baseSalary":{"currency":"BRL","value":{"minValue":100,"maxValue":200,"unitText":"DAY"}}}}
    ]}</script></html>
    """

    candidates = parse_job_postings(
        html,
        source_url="https://careers.example.invalid/jobs/42",
    )

    assert len(candidates) == 1
    candidate = candidates[0]
    assert candidate.external_id == "job-42"
    assert candidate.organization == "Empresa Ficticia"
    assert candidate.location == "Recife, PE, BR"
    assert candidate.salary == {"currency": "BRL", "min": 100, "max": 200, "unit": "DAY"}
    assert candidate.description == "Python"


def test_rss_and_atom_preserve_guid_dates_and_conditional_validators() -> None:
    xml = """<?xml version="1.0"?><rss version="2.0"><channel>
      <item><guid>job-1</guid><title>Vaga Ficticia</title>
      <link>https://jobs.example.invalid/1</link><description>Python</description>
      <pubDate>Fri, 01 Aug 2026 12:00:00 GMT</pubDate></item>
    </channel></rss>"""
    candidates = parse_feed_candidates(
        xml,
        feed_url="https://jobs.example.invalid/feed.xml",
        source_name="Feed Ficticio",
    )
    assert candidates[0].external_id == "job-1"
    assert candidates[0].source_kind == "rss"
    assert candidates[0].posted_at is not None

    class ConditionalClient:
        def __init__(self) -> None:
            self.calls: list[tuple[str, str]] = []

        def fetch_conditional(
            self,
            url: str,
            *,
            etag: str = "",
            last_modified: str = "",
            delay_seconds: float = 2.0,
        ) -> FetchResult:
            del url, delay_seconds
            self.calls.append((etag, last_modified))
            if etag:
                return FetchResult(
                    url="https://jobs.example.invalid/feed.xml", status_code=304, not_modified=True
                )
            return FetchResult(
                url="https://jobs.example.invalid/feed.xml",
                status_code=200,
                text=xml,
                etag='"fixture-v1"',
                last_modified="Fri, 01 Aug 2026 12:00:00 GMT",
            )

        def fetch(self, url: str, *, delay_seconds: float = 2.0) -> FetchResult:
            raise AssertionError((url, delay_seconds))

    client = ConditionalClient()
    connector = RssFeedConnector(client)
    source = ScrapingSource(
        name="Feed Ficticio",
        type="rss",
        url="https://jobs.example.invalid/feed.xml",
    )
    first = connector.collect(source)
    second = connector.collect(source)
    assert first.new_count == 1
    assert second.new_count == 0
    assert client.calls[1][0] == '"fixture-v1"'


def _source(kind: str, url: str) -> ScrapingSource:
    return ScrapingSource(name="Minha lista", type=kind, url=url)


def test_greenhouse_says_which_company_and_when_the_job_was_published() -> None:
    """Fields as the public API gives them since at least December 2026; the job is made up."""
    job = {
        "id": 7,
        "title": "Analista Fictícia",
        "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/7",
        "company_name": "Empresa Fictícia",
        "first_published": "2026-10-01T09:00:00-03:00",
        "updated_at": "2026-12-22T11:47:01-05:00",
    }
    source = _source("greenhouse", "https://job-boards.greenhouse.io/acme")
    client = FixtureClient({"jobs": [job], "meta": {"total": 1}})
    (candidate,) = GreenhouseConnector(client).collect_candidates(source)
    # Before: the name the person gave to the source, and the date of the last edit.
    assert candidate.organization == "Empresa Fictícia"
    assert candidate.posted_at == datetime.fromisoformat("2026-10-01T09:00:00-03:00")


def test_lever_keeps_the_headings_and_the_closing_text_of_the_job() -> None:
    job = {
        "id": "a",
        "text": "Analista Fictícia",
        "hostedUrl": "https://jobs.lever.co/acme/a",
        "descriptionPlain": "Sobre a vaga.",
        "lists": [
            {"text": "Obrigatório:", "content": "<li>SQL</li><li>Inglês</li>"},
            {"text": "Desejável", "content": "<li>Python</li>"},
        ],
        "additionalPlain": "Vale-refeição e plano de saúde.",
        "workplaceType": "hybrid",
    }
    client = FixtureClient([job])
    (candidate,) = LeverConnector(client).collect_candidates(
        _source("lever", "https://jobs.lever.co/acme")
    )
    lines = [line for line in candidate.description.split("\n") if line]
    # Before: SQL and Python in one list, and no closing text.
    assert lines == [
        "Sobre a vaga.",
        "Obrigatório:",
        "SQL",
        "Inglês",
        "Desejável",
        "Python",
        "Vale-refeição e plano de saúde.",
    ]


def test_lever_in_europe_is_asked_in_europe() -> None:
    for url in ("https://jobs.eu.lever.co/acme", "https://api.eu.lever.co/v0/postings/acme"):
        client = FixtureClient([])
        assert LeverConnector(client).collect_candidates(_source("lever", url)) == []
        # Before: api.lever.co, where another company may have the same name.
        assert client.urls == ["https://api.eu.lever.co/v0/postings/acme?mode=json"]


@pytest.mark.parametrize(
    ("connector", "kind", "url"),
    [
        (GreenhouseConnector, "greenhouse", "https://boards.greenhouse.io/acme"),
        (LeverConnector, "lever", "https://jobs.lever.co/acme"),
    ],
)
def test_a_refused_request_is_a_failure_and_not_a_crash(
    connector: type[GreenhouseConnector | LeverConnector], kind: str, url: str
) -> None:
    class Refusing:
        def fetch(self, url: str, *, delay_seconds: float = 2.0) -> FetchResult:
            raise OSError("Coleta pública falhou com HTTP 404.")

    result = connector(Refusing()).collect(_source(kind, url))
    assert result.failures == ["Coleta pública falhou com HTTP 404."]


def test_a_feed_is_read_as_text_and_not_as_markup() -> None:
    """Real feeds carry HTML in the description."""
    xml = """<rss version="2.0"><channel><item><title>Vaga Fictícia</title>
      <link>https://jobs.example.invalid/1</link>
      <description>Recife, PE &lt;p&gt;Python&lt;/p&gt;&lt;ul&gt;&lt;li&gt;Listas
      &amp;lt;T&amp;gt;&lt;/li&gt;&lt;/ul&gt;&lt;script&gt;x()&lt;/script&gt;</description>
    </item></channel></rss>"""
    (candidate,) = parse_feed_candidates(
        xml, feed_url="https://jobs.example.invalid", source_name="F"
    )
    assert candidate.description.split() == ["Recife,", "PE", "Python", "Listas", "<T>"]


@pytest.mark.parametrize(
    "answer",
    [
        "<!doctype html><html><body><br>Vagas</body></html>",
        "<html><body>Vagas</body></html>",
        '{"jobs": []}',
        "",
    ],
)
def test_a_page_in_place_of_a_feed_is_named_as_such(answer: str) -> None:
    class Page:
        def fetch(self, url: str, *, delay_seconds: float = 2.0) -> FetchResult:
            return FetchResult(url=url, status_code=200, text=answer)

    result = RssFeedConnector(Page()).collect(_source("rss", "https://jobs.example.invalid/vagas"))
    # Before: "syntax error: line 1, column 0", or no job and no failure at all.
    assert result.failures == [
        "O endereço não respondeu com um feed RSS ou Atom. Use o link do feed, não o da página."
    ]


def test_a_feed_without_jobs_is_not_a_failure() -> None:
    class Empty:
        def fetch(self, url: str, *, delay_seconds: float = 2.0) -> FetchResult:
            return FetchResult(url=url, status_code=200, text="<rss><channel/></rss>")

    result = RssFeedConnector(Empty()).collect(_source("rss", "https://jobs.example.invalid/feed"))
    assert (result.failures, result.opportunities, result.scraping_performed) == ([], [], True)
