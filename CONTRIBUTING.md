# Contributing to Vidyarthi

Thanks for contributing. Vidyarthi is an atomic Python monorepo with a
build-free HTML UI. Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) before
changing package boundaries.

## Setup

```bash
uv sync --all-packages
```

Requires uv and Python 3.13. The workspace installs every package and the
`vidyarthi` command.

## Before a pull request

```bash
uv run python -m compileall packages apps/cli
uv run python tools/check_imports.py
uv run python tools/check_atomic_html.py
uv run vidyarthi validate courses/cybersecurity-101
uv run pytest -q
```

All five checks run in CI. The import checker rejects a feature package that
imports another feature package. Feature packages may import `core` only; only
`apps/*` compose them.

## Changing a package

- Keep one responsibility per file, named after that responsibility.
- Use strict Pydantic models at package boundaries (`extra="forbid"` by default).
- Keep modules stateless; pass data in and return data.
- Add or update tests under `tests/`.
- Update the matching JSON schema in `schemas/` when a wire contract changes.

## Changing a UI component

Every file in `apps/web/components/` must remain a complete, independent HTML
document:

- inline CSS and inline JavaScript only
- no framework, CDN, build step, or external asset
- keep the `@component`, `@inputs`, and `@outputs` contract comment
- persist only under `vidyarthi.*`; never persist private keys or API keys
- navigate through `postMessage`, not by linking to another component
- add the component to the `COMPONENTS` list in `apps/web/index.html`
- run `uv run python tools/check_atomic_html.py`

## Scope

Keep the project local-first. Do not add a blockchain, DAO, token, NFT, or
biometric proctoring. AI features are BYOK and must disclose local versus
remote inference before transmitting learner data.

## Code of conduct

By participating, you agree to abide by the project's Contributor Code of
Conduct.
