from tests.api_test_helpers import JOB_TEXT, api_client


def test_job_extract_returns_structured_job_without_raw_text_by_default() -> None:
    client = api_client()

    response = client.post("/api/v1/job/extract", json={"job_text": JOB_TEXT})

    assert response.status_code == 200
    payload = response.json()
    job = payload["data"]["job"]
    assert payload["ok"] is True
    assert job["title"] == "Desenvolvedor Backend Python"
    assert "Python" in job["required_skills"]
    assert job["raw_text"] == ""


def test_job_extract_returns_validation_error_for_empty_payload() -> None:
    client = api_client()

    response = client.post("/api/v1/job/extract", json={"job_text": ""})

    assert response.status_code == 422
    payload = response.json()
    assert payload["ok"] is False
    assert payload["error"]["code"] == "invalid_payload"


def test_an_invalid_body_is_refused_without_being_sent_back() -> None:
    client = api_client()
    binary = client.post("/api/v1/resume/read-file", files={"file": ("a.pdf", b"\x93\xff\x00")})
    wrong = client.post("/api/v1/settings/ai", json={"api_key": ["segredo-ficticio"]})

    assert (binary.status_code, wrong.status_code) == (422, 422)
    assert "segredo-ficticio" not in wrong.text
    assert wrong.json()["error"]["details"]["errors"][0]["loc"] == ["body", "api_key"]
