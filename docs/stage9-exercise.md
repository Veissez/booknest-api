# Isolated BookNest practice-6 stage-9 fixture

This temporary branch starts at PR #3 SHA 59aa762d2698426d45c8bc8398ba6918eccccf88.
It supplies Alembic, a books(id, title) migration, five baseline API/DB tests,
and CI test/build jobs so that two educational failures can be reviewed.
It is not the completed practice-6 implementation or acceptance of any ADR.
Nothing is merged into main or PR #3. No GHCR publication is configured here.
The two failure PRs target main only to trigger existing protected-branch CI;
their descriptions identify this shared fixture and each failure/fix SHA.

CI uses a fresh postgres:16 service. Run uv sync --locked, set DATABASE_URL
for an isolated disposable PostgreSQL, then uv run alembic upgrade head and
uv run pytest --cov=main --cov=settings --cov-report=term-missing.
Do not use a working database. Test jobs clean service containers automatically.
Required settings remain unchanged: only lint/secrets are required by the
existing main ruleset, test/build are observable jobs but are not claimed Required.
Both exercise PRs must remain open and must never be merged until the owner
explicitly decides their later cleanup after external review.
