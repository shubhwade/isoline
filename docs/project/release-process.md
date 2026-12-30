# Release process

The next candidate is 0.10.0. The provider protocol and additional JSON objects are
still evolving. No API or CLI removals are planned. A 1.0 commitment would be premature.

## Configure once

1. Grant the GitHub connector access to `shubhwade/isoline` including Contents,
   Pull requests and Workflows write permission. Use protected main and tag rules.
2. In GitHub Settings → Environments, create `testpypi` and `pypi`. Restrict both to
   version tags and require reviewers. In Actions variables set `RELEASES_DISABLED=true`
   until release review finishes.
3. On **each** of TestPyPI and PyPI, register trusted publishers for both `isoline` and
   `telmus`. Owner `shubhwade`, repository `isoline`, workflow `publish.yml`,
   environment `testpypi` or `pypi` respectively. For an unregistered TestPyPI name,
   create a pending publisher. The workflow uses OIDC only.
4. Configure GitHub Pages to serve the root of `gh-pages`. Connect the GitHub
   repository in Vercel with root directory `website`, Other framework, no build step,
   production branch `main`. Verify preview headers and links before merging.

## Before tagging

Resolve the [release blockers](roadmap.md), check that CI is green
on main, then run the **Full matrix** and **Apple silicon** workflows on main from the
Actions tab. Together they cover Python 3.10–3.14 on Linux, Windows and macOS, and clean
installs. Re-run any job that GitHub cancels before it starts. Then check the install smoke tests, CodeQL, Bandit, pip-audit and
strict MkDocs build. Re-run the generator for any interface or inline website changes.

```bash
python -m pip install -e ".[dev]"
python .github/scripts/reference.py
python .github/scripts/website_csp.py
ruff check isoline tests
mypy --strict isoline
pytest --cov=isoline.core --cov-fail-under=90
python .github/scripts/smoke.py --budget
mkdocs build --strict
python -m build
python -m build legacy/telmus-shim --outdir "$PWD/dist"
python -m twine check --strict dist/*
```

Update the preview labels and changelog date once the candidate is approved. Confirm
both version numbers are unused on **both** indexes. Set `RELEASES_DISABLED=false`
only after all gates pass. Use a signing key verified on your GitHub account.

```bash
git switch main
git pull --ff-only
git tag -s v0.10.0 -m "Isoline 0.10.0"
git tag -v v0.10.0
git push origin refs/tags/v0.10.0
gh run list --workflow publish.yml --limit 3
```

Approve TestPyPI first. The workflow checks GitHub's tag verification, builds both
packages, uploads them to TestPyPI, compares the re-downloaded wheels byte for byte,
installs them in a clean environment and exercises the synthetic CLI. Only then approve
production. After three-platform installation checks, GitHub receives the release
notes, contributors, wheels and source archives. Do not move a published tag. For
a bad release, disable publishing, yank affected files as appropriate and issue a patch.

## List the MCP server

The [MCP registry](https://modelcontextprotocol.io/registry/quickstart) reads `server.json` and
checks that the README of that exact version on PyPI contains the `mcp-name` line, so publish to
it only after the PyPI release is live. A test keeps the version in `server.json` equal to the
package version. Install `mcp-publisher` as described in the quickstart, then run:

```bash
mcp-publisher login github
mcp-publisher publish
```

## Production checks

Verify the installed versions and public docs, website, reports, links, security headers,
and combined pepy download badge. Check the Pages and Vercel deployment commit IDs.
Run Lighthouse on the production URL with performance, accessibility, SEO and best
practices enabled. Confirm keyboard and screen-reader operation separately.
