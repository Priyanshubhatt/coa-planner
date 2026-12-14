# Build notes

One short entry per task: what was built and why.

## T1: repo skeleton
Set up a `src/` layout package (`coa`), a `pyproject.toml` with only two runtime dependencies
(pydantic, PyYAML) plus pytest and ruff for development, and a `.gitignore` that keeps `.env`
and the virtual env out of git. The `src/` layout means tests run against the installed package,
not whatever happens to be in the current folder.
