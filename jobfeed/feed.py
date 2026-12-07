"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
TRACKING_PARAMS = {"gclid", "fbclid", "mc_cid", "mc_eid"}  # plus anything starting with utm_
DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

def load(path=DATA_FILE):
    """Read the jobs file. Fails loudly on a bad file: an empty feed would hide the problem."""
    with open(path, encoding="utf-8") as f:
        try:
            jobs = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"{path} is not valid JSON: {e}") from e
    if not isinstance(jobs, list):
        raise ValueError(f"{path} should hold a list of jobs, got {type(jobs).__name__}")
    return jobs

def _text(value):
    """Field as a string; None -> "", numbers -> "1". Data is user-supplied, don't trust types."""
    return "" if value is None else str(value)

def normalize_city(city):
    c = " ".join(_text(city).split())  # trim and collapse inner spaces
    return CITY_ALIASES.get(c.lower(), c.title())

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = _text(experience).lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    if not nums:
        return None
    lowest = min(int(n) for n in nums)
    if "month" in e and "year" not in e and "yr" not in e:
        return lowest // 12  # "6 months" is 0 years, not 6
    return lowest

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1

def canonical_url(url):
    """The link without tracking params (utm_*, gclid, fbclid) or #fragment."""
    url = _text(url).strip()
    if not url:
        return ""
    try:
        p = urlsplit(url)
    except ValueError:  # e.g. "http://[bad" - still dedupe on the raw text
        return url.casefold()
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
             if not (k.lower().startswith("utm_") or k.lower() in TRACKING_PARAMS)]
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), urlencode(query), ""))

def _fold(s):
    return " ".join(_text(s).split()).casefold()

def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city + link).

    Case, extra spaces, city aliases and tracking params on the link are ignored.
    The link is in the key because different posts can share company/title/city
    (e.g. one fresher opening and one 3-5 yr opening). Keeps the first copy.
    """
    seen, out = set(), []
    for j in jobs:
        if not isinstance(j, dict):  # skip null / junk entries instead of crashing the feed
            continue
        k = (_fold(j.get("company")), _fold(j.get("title")),
             normalize_city(j.get("city")), canonical_url(j.get("url")))
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out

def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j.get("city"))) for j in dedupe(jobs) if is_fresher(j)]

def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter the cleaned feed by city and a piece of the job title, newest first.

    city is matched after normalising ("bangalore" finds Bengaluru posts).
    role_contains is a case-insensitive substring of the title.
    fresher_only=False still dedupes and normalises cities, it just keeps
    posts that ask for more experience.
    """
    if fresher_only:
        pool = fresher_feed(jobs)
    else:
        pool = [dict(j, city=normalize_city(j.get("city"))) for j in dedupe(jobs)]
    if _text(city).strip():
        want = normalize_city(city)
        pool = [j for j in pool if j["city"] == want]
    if _text(role_contains).strip():
        q = _fold(role_contains)
        pool = [j for j in pool if q in _fold(j.get("title"))]
    # newest first; ties keep file order (sorted is stable, reverse=True keeps that)
    return sorted(pool, key=_posted_on, reverse=True)

def _posted_on(job):
    """posted_on as a date; missing or malformed dates sort as oldest."""
    try:
        return date.fromisoformat(_text(job.get("posted_on")).strip())
    except ValueError:
        return date.min
