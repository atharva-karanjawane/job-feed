# job-feed (Beep hiring task, backend track)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed,
and `app.py` serves it over HTTP. What I fixed and why is in `NOTES.md`; the original task is in `ISSUE.md`.

Live (Vercel): https://job-feed-starter.vercel.app/jobs?city=Pune&q=analyst

## Run

```
pip install -r requirements-dev.txt
pytest -q
uvicorn app:app --reload
```

Then open http://localhost:8000/jobs?city=Pune&q=analyst

## API

`GET /jobs` returns a JSON list, newest first. Total count is in the `X-Total-Count` header.

| param | default | |
|---|---|---|
| `city` | all | matched after cleaning, so `bangalore` finds Bengaluru |
| `q` | all | case-insensitive part of the job title |
| `fresher_only` | `true` | `false` keeps posts asking for more experience |

Same thing in Python: `search(load(), city="Pune", role_contains="analyst")`.
