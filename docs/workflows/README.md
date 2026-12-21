# CI workflow

`test.yml` here is the ready-to-use GitHub Actions workflow (unit tests on
Python 3.9 and 3.12, plus CLI smoke tests). It is not in `.github/workflows/`
yet because the token used for the initial push did not have GitHub's
`workflow` scope.

A maintainer can enable it in one step: move `docs/workflows/test.yml` to
`.github/workflows/test.yml` (in the GitHub web UI or a clone with workflow
scope) and commit. No other change is needed.
