import json
import pytest
from jobfeed.feed import dedupe, fresher_feed, is_fresher, search, load

BASE = {"id": "1", "title": "Data Analyst", "company": "Acme", "city": "Pune",
        "experience": "Fresher", "posted_on": "2026-11-10", "url": "https://x/1"}

def test_malformed_url_does_not_crash_dedupe():
    rows = [dict(BASE, url="http://[bad"), dict(BASE, url="http://[bad")]
    assert len(dedupe(rows)) == 1

def test_non_string_fields():
    assert is_fresher(dict(BASE, experience=1))
    assert not is_fresher(dict(BASE, experience=3))
    assert fresher_feed([dict(BASE, city=411001)])[0]["city"] == "411001"

def test_null_and_junk_entries_are_skipped():
    assert len(fresher_feed([BASE, None, "oops", 7])) == 1

def test_search_with_non_string_filters():
    assert search([BASE], city=5) == []
    assert len(search([BASE], role_contains=None)) == 1

def test_bad_dates_sort_last_not_first():
    rows = [dict(BASE, id="bad", url="https://x/a", posted_on="27/11/2026"),
            dict(BASE, id="new", url="https://x/b", posted_on="2026-11-30"),
            dict(BASE, id="none", url="https://x/c", posted_on=None),
            dict(BASE, id="old", url="https://x/d", posted_on="2026-11-01")]
    assert [r["id"] for r in search(rows)] == ["new", "old", "bad", "none"]

@pytest.mark.parametrize("content, msg", [("{not json", "not valid JSON"), ('{"a": 1}', "list of jobs")])
def test_load_rejects_bad_files_clearly(tmp_path, content, msg):
    f = tmp_path / "jobs.json"
    f.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=msg):
        load(f)

def test_load_missing_file_still_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load(tmp_path / "nope.json")
