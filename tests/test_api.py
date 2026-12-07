import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")  # TestClient needs it; skip instead of breaking a bare `pytest` run

from fastapi.testclient import TestClient
from app import app, JOBS
from jobfeed.feed import search

client = TestClient(app)

def test_jobs_matches_search():
    r = client.get("/jobs", params={"city": "Pune", "q": "analyst"})
    assert r.status_code == 200
    assert r.json() == search(JOBS, city="Pune", role_contains="analyst")
    assert r.headers["X-Total-Count"] == str(len(r.json()))

def test_jobs_without_filters_is_whole_fresher_feed_newest_first():
    rows = client.get("/jobs").json()
    assert len(rows) == 206
    dates = [j["posted_on"] for j in rows]
    assert dates == sorted(dates, reverse=True)

def test_city_alias_and_case():
    a = client.get("/jobs?city=bangalore").json()
    assert a and a == client.get("/jobs?city=BENGALURU").json()
    assert {j["city"] for j in a} == {"Bengaluru"}

def test_fresher_only_false():
    assert len(client.get("/jobs?fresher_only=false").json()) == 300

def test_unknown_city_is_empty_not_error():
    r = client.get("/jobs?city=Atlantis")
    assert r.status_code == 200 and r.json() == []

def test_bad_input_is_422():
    assert client.get("/jobs?fresher_only=maybe").status_code == 422
    assert client.get("/jobs", params={"q": "x" * 101}).status_code == 422

def test_unexpected_error_is_json_500_without_internals(monkeypatch):
    import app as app_module
    def boom(*a, **k):
        raise RuntimeError("secret internals")
    monkeypatch.setattr(app_module, "search", boom)
    r = TestClient(app, raise_server_exceptions=False).get("/jobs")
    assert r.status_code == 500
    assert r.json() == {"detail": "Internal server error"}
    assert "secret" not in r.text

def test_wrong_method_and_route():
    assert client.post("/jobs").status_code == 405
    assert client.get("/nope").status_code == 404
