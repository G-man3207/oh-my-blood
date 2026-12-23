Build a small notes server in one file, `server.py`. Python 3 standard library only, with SQLite for storage.

    python server.py --port 8000 --db notes.db

It listens on 127.0.0.1. Notes survive a restart. Every answer that has a body is JSON with `Content-Type: application/json`. A note looks like this, with tags in the order given and without repeats:

    {"id": 1, "title": "Milk", "body": "two litres", "tags": ["shop"], "created": "2024-05-01T10:00:00Z", "updated": "2024-05-01T10:00:00Z"}

- `POST /notes` with `title` (needed, not blank, at most 200 characters), `body` (default `""`) and `tags` (default `[]`, a list of strings) answers 201 with the note.
- `GET /notes/ID` answers with the note.
- `GET /notes` answers `{"notes": [...], "total": N}`, newest first (the highest ID). `?tag=NAME` keeps notes with exactly that tag, `?q=TEXT` keeps notes with the text in the title or body and ignores case, and both can be combined. `?limit=` (default 20, 1 to 100) and `?offset=` (default 0) pick a page; `total` counts every match. In `q`, `%` and `_` are ordinary characters.
- `PATCH /notes/ID` changes only the fields it gets, with the same rules, sets `updated`, and answers with the note.
- `DELETE /notes/ID` answers 204 without a body.

Mistakes answer `{"error": "..."}`: 400 for invalid JSON, a field that breaks a rule, an unknown field or a bad `limit` or `offset`; 404 for an unknown note or path; 405 for a method the path doesn't have. The server handles requests at the same time and never answers 500 to any of the above.
