# Contributing

Use Python 3.12 and Docker Compose. Run:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python manage.py migrate
.venv/bin/pytest -q
```

Run `python manage.py generate_fixtures` after fixture changes and evaluate held-out fixtures before merging. Do not tune rules on held-out failures. Keep CHANGELOG.md append-only and add a dated entry for verified implementation changes.
