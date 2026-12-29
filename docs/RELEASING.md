# Releasing

## One-time PyPI setup (maintainer)

1. Create an account on https://pypi.org and enable two-factor authentication.
2. Under *Your account → Publishing → Add a new pending publisher*, enter:
   * PyPI project name: `quick-astro-engine`
   * Owner: `ancient-techie`, repository: `quick_astro_engine`
   * Workflow: `release.yml`, environment: `pypi`
3. In GitHub, go to *Settings → Environments*, create an environment named `pypi`, and optionally require your approval for it.

No token is stored anywhere: GitHub proves the workflow's identity to PyPI.

## Each release

1. Update `version` in `pyproject.toml` and `__version__` in `src/quick_astro_engine/__init__.py`, and add a CHANGELOG entry.
2. Commit, then tag and push: `git tag v1.0.0 && git push origin v1.0.0`.
3. The *Release* workflow runs the tests, builds the sdist and wheel, and publishes them to PyPI.

## Before tagging v1.0.0

The checklist in docs/13_roadmap.md (Phase 9): owner reference data (Jagannatha Hora exports, Thirukanitha almanac pages), printed sources for the matching tables, and the remaining UNVERIFIED items in docs/14_risks_feasibility.md reviewed.
