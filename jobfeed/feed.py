"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
TRACKING_PARAMS = {"gclid", "fbclid", "mc_cid", "mc_eid"}  # plus anything starting with utm_
DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

def load(path=DATA_FILE):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def normalize_city(city):
    c = " ".join((city or "").split())  # trim and collapse inner spaces
    return CITY_ALIASES.get(c.lower(), c.title())

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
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
    if not url:
        return ""
    p = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
             if not (k.lower().startswith("utm_") or k.lower() in TRACKING_PARAMS)]
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), urlencode(query), ""))

def _fold(s):
    return " ".join((s or "").split()).casefold()

def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city + link).

    Case, extra spaces, city aliases and tracking params on the link are ignored.
    The link is in the key because different posts can share company/title/city
    (e.g. one fresher opening and one 3-5 yr opening). Keeps the first copy.
    """
    seen, out = set(), []
    for j in jobs:
        k = (_fold(j.get("company")), _fold(j.get("title")),
             normalize_city(j.get("city")), canonical_url(j.get("url")))
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out

def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j.get("city"))) for j in dedupe(jobs) if is_fresher(j)]
