# Vidyarthi - Digital Distributed University

[Open the learning UI on GitHub Pages](https://charudatta10.github.io/VidyantInstitute/).
The assessment lab computes weighted scores with an embedded WebAssembly module
(`tools/rubric.wat`); this is a local preview of supplied test outcomes, not a
sandbox that runs submissions. The remaining components use browser APIs.
Pages does not run the Python CLI or host user data.

Vidyarthi is a peer-to-peer, AI-assisted micro-learning university: versioned
course packages, an offline-first web UI, portable assessment jobs, user-owned
AI providers, peer sync, and signed credentials.

The repository is an **atomic Python monorepo** with a build-free,
single-file-per-component HTML UI.

- **Local-first**, not unconditionally decentralized.
- **No blockchain, DAO, token, or NFT.** Signed records replicated across peers
  are the starting point; consensus is added only if a demonstrated governance
  need justifies it.
- **No biometric proctoring.** Assessment relies on deterministic tests,
  evidence, and scoped human review.
- **BYOK AI.** Keys stay in memory or session storage and are never persisted
  in plain text or written to repositories.

Full decision log: [docs/DECISIONS.md](docs/DECISIONS.md).
Architecture rules: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.13.

```bash
git clone https://github.com/charudatta10/VidyantInstitute.git
cd VidyantInstitute

uv sync --all-packages     # install the workspace
uv run pytest -q           # 46 package, CLI, and UI tests

uv run vidyarthi info
uv run vidyarthi validate courses/cybersecurity-101
uv run vidyarthi courses
uv run vidyarthi serve --open
```

`vidyarthi serve` serves `apps/web/` at <http://127.0.0.1:8080/>. Every
component also opens directly from disk without a server or build step.

## Monorepo layout

```text
apps/
  cli/                  single composition root: `vidyarthi` command
  web/                  composition shell + one atomic file per component
    index.html
    components/*.html
packages/
  core/                 contracts, Ed25519 identity, BYOK adapters
  mooc/                 course manifests and on-disk validation
  exam/                 portable assessment jobs, rubrics, reports
  credentials/          credential issuance, verification, append-only log
  p2p/                  sync rules, scoped roles, reputation
courses/                sample course packages
schemas/                published JSON schemas
tools/                  import checker, atomic-HTML checker, Pages builder
tests/                  package, CLI, and UI tests
docs/                   decisions and architecture
pipelight/              CI pipeline definition
pocketbase/             optional coordination schema
```

### Dependency rule

```text
apps/*  ->  any package
packages/core  ->  nothing internal
packages/{mooc,exam,credentials,p2p}  ->  core only
```

Feature packages never import one another. `apps/cli` is the only place that
composes them. `uv run python tools/check_imports.py` enforces this in CI.

Every package boundary uses strict Pydantic models. `extra="forbid"` is the
default for shared contracts; models that must preserve forward-compatible
payloads opt in explicitly. Modules are stateless: callers pass data in and get
data back.

## Atomic web UI

`apps/web/index.html` is the composition root. It renders navigation and loads
one component at a time in an iframe:

| Group | Components |
| --- | --- |
| Learn | `catalog`, `lesson`, `quiz`, `tutor` |
| Assess and certify | `assessment`, `credential-issue`, `credential-verify` |
| Community | `sync`, `roles`, `reputation` |
| You | `profile`, `progress`, `settings` |

Each file in `apps/web/components/` is a complete HTML document with inline CSS
and inline JavaScript:

- no framework, CDN, build step, font, or network asset
- independently openable and usable
- communicates with the shell through `postMessage`
- persists only under `vidyarthi.*` `localStorage` keys
- never persists signing keys or provider API keys to `localStorage`

Run `uv run python tools/check_atomic_html.py` after editing a component. The
checker verifies the document shape, inline-only assets, the `@component`
contract comment, and the storage-key prefix.

### Local data keys

| Key | Purpose |
| --- | --- |
| `vidyarthi.theme` | `auto`, `light`, or `dark` |
| `vidyarthi.profile` | local learner id and public key |
| `vidyarthi.keyBackend` | session key backend marker (sessionStorage) |
| `vidyarthi.signingKey` | private key (sessionStorage only) |
| `vidyarthi.catalog` | imported course manifests |
| `vidyarthi.activeCourse` | selected course |
| `vidyarthi.progress` | lesson completion events |
| `vidyarthi.xp` | engagement points (never competency) |
| `vidyarthi.attempts` | per-question attempts |
| `vidyarthi.quizState` | in-progress quiz answers |
| `vidyarthi.competency` | evidence-bound outcome scores |
| `vidyarthi.provider` | BYOK configuration without the API key |
| `vidyarthi.providerKey` | API key (sessionStorage only) |
| `vidyarthi.tutorLog` | local tutor conversation log |
| `vidyarthi.reports` | unsigned assessment reports |
| `vidyarthi.credentials` | signed credentials |
| `vidyarthi.reputationLog` | peer contribution ledger |
| `vidyarthi.activity` | activity days used for streaks |

## CLI

```text
vidyarthi info
vidyarthi validate [course_dir]
vidyarthi courses [--root courses]
vidyarthi assess --job JOB [--submission FILE] [--rubric FILE] [--outcomes FILE]
vidyarthi serve [--root DIR] [--port 8080] [--open]
vidyarthi keygen [--out DIR]
vidyarthi verify --credential FILE --verify-key FILE
```

The browser and Python signers share the same canonical JSON rule (sorted keys,
compact separators, UTF-8), so a credential signed in the UI verifies with the
CLI and the reverse. Ed25519 is the default; the `hmac-dev` stdlib fallback is
labelled in the credential and is for local demos only.

## Assessment contract

A portable job declares `course_id`, `course_revision`, `submission_id`,
`runner`, `tests`, and resource `limits`. Network access is **false** and cannot
be enabled in a default job. A runner establishes that tests passed; it does not
establish authorship, rubric validity, credit, or degree entitlement.

Reports are unsigned evidence until a separate signing component signs them.
The UI labels every preview `unauthorized-local-preview`.

## Credential kinds

The UI and schemas distinguish three kinds:

- `community` - peer or community review (the default)
- `institution` - a named institution's authority
- `legally-recognized` - requires external authority

A cryptographically valid record is not automatically a legally recognized
degree. Verification proves integrity and key possession, not accreditation.

## Checks

```bash
uv run python -m compileall packages apps/cli
uv run python tools/check_imports.py
uv run python tools/check_atomic_html.py
uv run vidyarthi validate courses/cybersecurity-101
uv run pytest -q
uv run python tools/build_pages.py   # writes site/
```

GitHub Actions runs the same checks. The Pages workflow publishes the static UI
only; it does not host learner data.

## Roadmap

1. **Local prototype** - offline UI, versioned course, quiz engine, local
   progress, signed credential preview.
2. **AI factory** - BYOK, staged course generation, schema validation,
   draft-review-publish.
3. **Pipelight assessment** - restricted runners, deterministic fixtures,
   signed reports.
4. **Peer collaboration** - repository sync, signed discussions, projects.
5. **Portable credentials** - issuer policy, revocation, cross-community
   recognition.
6. **Distributed governance** - replicated policy, only where a demonstrated
   need justifies consensus.

## License

MIT per [LICENSE](LICENSE).
