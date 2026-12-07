from jobfeed.feed import search, fresher_feed, load, min_years

def job(id, title="Data Analyst", city="Pune", exp="Fresher", day="2026-11-10", company="Acme Labs"):
    return {"id": id, "title": title, "company": company, "city": city,
            "experience": exp, "posted_on": day, "url": f"https://x/{id}"}

JOBS = [
    job("a", day="2026-11-01"),
    job("b", city="PUNE", day="2026-11-20"),
    job("c", city="bangalore", title="Backend Engineer", day="2026-11-15"),
    job("d", exp="3-5 years", day="2026-11-30"),
    job("e", title="DATA ANALYST", city="Gurgaon", exp="0-2 yrs", day="2026-11-05"),
]

def ids(rows):
    return [r["id"] for r in rows]

def test_defaults_to_freshers_newest_first():
    assert ids(search(JOBS)) == ["b", "c", "e", "a"]

def test_city_is_normalised_on_both_sides():
    assert ids(search(JOBS, city="pune")) == ["b", "a"]
    assert ids(search(JOBS, city="Bengaluru")) == ["c"]
    assert ids(search(JOBS, city="gurugram")) == ["e"]

def test_role_contains_ignores_case_and_spaces():
    assert ids(search(JOBS, role_contains="  analyst ")) == ["b", "e", "a"]
    assert ids(search(JOBS, city="Pune", role_contains="analyst")) == ["b", "a"]

def test_fresher_only_false_keeps_experienced_posts():
    assert ids(search(JOBS, city="Pune", fresher_only=False)) == ["d", "b", "a"]

def test_blank_filters_mean_no_filter():
    assert ids(search(JOBS, city="", role_contains="  ")) == ids(search(JOBS))

def test_no_match_is_empty_list():
    assert search(JOBS, city="Chennai") == []

def test_real_data():
    jobs = load()
    feed = fresher_feed(jobs)
    assert len(jobs) == 325 and len(feed) == 206
    assert all(min_years(j["experience"]) <= 1 for j in feed)
    assert {j["city"] for j in feed} == {"Bengaluru", "Gurugram", "Hyderabad", "Mumbai", "New Delhi", "Pune", "Remote"}
    rows = search(jobs, city="Pune", role_contains="analyst")
    assert [r["posted_on"] for r in rows] == sorted((r["posted_on"] for r in rows), reverse=True)
