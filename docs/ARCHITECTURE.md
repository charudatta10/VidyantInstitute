# Architecture

This document records the structural rules that the code enforces. The
decision history lives in [DECISIONS.md](DECISIONS.md); this file is the
day-to-day map.

## Why an atomic monorepo

The system has five independent domains: shared contracts, courses,
assessment, credentials, and peer coordination. They change at different
speeds and must be testable without dragging the whole application in. The
monorepo makes the boundaries visible and cheap to check.

```text
apps/cli        composition root (imports every package)
apps/web        static UI (no Python imports)
packages/core   shared vocabulary and primitives
packages/mooc   course package validation
packages/exam   assessment jobs, rubrics, reports
packages/credentials  issuance, verification, append-only log
packages/p2p    sync, roles, reputation
```

## Dependency rules

1. `packages/core` may not import any other internal package.
2. A feature package (`mooc`, `exam`, `credentials`, `p2p`) may import
   `core` and itself only.
3. Feature packages may not import one another.
4. `apps/*` may import every package. Only apps compose cross-domain workflows.
5. `tools/check_imports.py` fails CI on any violation.

These rules are deliberately stricter than Python requires. The goal is that a
reviewer can read one package without learning the others.

## Atomic files

Each file owns one responsibility and is named after it:

```text
packages/core/src/vidyarthi_core/contracts.py   shared Pydantic contracts
packages/core/src/vidyarthi_core/identity.py    canonical JSON + Ed25519
packages/core/src/vidyarthi_core/ai.py          BYOK configuration
packages/mooc/src/vidyarthi_mooc/course.py      course manifest validation
packages/exam/src/vidyarthi_exam/assessment.py  job, rubric, report
packages/credentials/.../issuer.py              build, sign, append-only log
packages/credentials/.../verifier.py            signature verification
packages/p2p/src/vidyarthi_p2p/sync.py          conflict rules
packages/p2p/src/vidyarthi_p2p/roles.py         scoped permissions
packages/p2p/src/vidyarthi_p2p/reputation.py    XP/reputation separation
```

A file may expose several related functions, but it should not grow a second
domain. Pure helpers stay beside their caller. No module keeps hidden mutable
global state; callers pass data in and get data back.

## Contracts

Pydantic models are the wire format at every boundary:

- shared contracts live in `vidyarthi_core.contracts`
- `extra="forbid"` by default, so unknown fields fail loudly
- models that must accept future fields opt in explicitly
- serialization uses `model_dump(mode="json")`
- `dump()` excludes `None` for compact wire payloads

The JSON schemas in `schemas/` document the same contracts for external tools.
When a contract changes, update the schema, the model, and the tests together.

## Identity and canonical JSON

`vidyarthi_core.identity` provides:

- canonical JSON: sorted keys, compact separators, UTF-8, no NaN
- Ed25519 sign/verify using PyNaCl, with a `cryptography` fallback
- `hmac-dev`, a symmetric stdlib fallback for broken environments

The browser components implement the same canonical JSON. A credential signed
in the UI therefore verifies in the CLI and vice versa. The `hmac-dev` backend
is labelled in the credential (`_dev_backend`) and must never be used for real
issuance.

Signing keys are excluded from `repr`, from provider serialization, and from
`localStorage`. The UI keeps them in `sessionStorage` only.

## Assessment trust boundary

`packages/exam` handles portable jobs, rubrics, and reports. It does not execute
tests. A runner adapter (Pipelight, WASM, or an isolated process) does that.

- Default jobs deny network access; the model rejects `network=true`.
- Resource limits are part of the contract.
- A report records the submission hash, test and rubric versions, runner,
  runtime, outcomes, score, rationale, signing identity, and timestamp.
- A test runner cannot establish authorship, rubric validity, or degree
  entitlement. Signing is a separate component.

## Credentials

`packages/credentials` builds and signs portable records:

- `credential_id`, `learner`, `course_id`, `course_revision`, outcomes,
  evidence reference, issuer, authority, policy, kind, and timestamp
- `kind` is a first-class field: `community`, `institution`, or
  `legally-recognized`
- verification is local and needs only the issuer's public key
- the append-only log hash-chains records; corrections and revocations are new
  records, never edits

A hash chain alone does not prevent equivocation. Readers must compare
histories across peers. No blockchain, token, or NFT is involved.

## Peer coordination

`packages/p2p` defines published rules instead of convenience defaults:

- course content: repository-history merge
- discussion: preserve identity and ordering
- learner progress: explicit event conflict rules
- credentials: verify the signed record; never merge

Roles are flat and scoped. The seven roles are learner, course-author,
course-reviewer, assessment-operator, credential-issuer, network-maintainer, and
community-moderator. Only `credential-issuer` may issue, and a credit policy must
still approve the course and kind. Token holdings never grant authority.

## UI atomicity

Every component is a complete HTML document:

- inline `<style>` and inline `<script>`
- no `<link>`, external `<script src>`, remote images, `@import`, or `url(http)`
- no iframes inside a component; the shell owns composition
- a contract comment with `@component`, `@inputs`, and `@outputs`
- storage keys prefixed `vidyarthi.`
- cross-component navigation through `postMessage`, not links

`tools/check_atomic_html.py` enforces these rules. `tools/build_pages.py`
refuses to publish if a component fails.

The shell groups navigation as Learn, Assess and certify, Community, and You.
Each component can also be opened directly, which keeps it usable in a
classroom, on a USB stick, or inside another host.

The assessment lab embeds the binary form of `tools/rubric.wat` in its
`rubricModule` constant. After editing the WAT, regenerate the constant from
the repository root with the command below. Paste the printed base64 into the
component; neither the site build nor learners need a WASM toolchain.

```sh
uv run --no-project --with wasmtime python -c "import base64,pathlib,wasmtime; print(base64.b64encode(wasmtime.wat2wasm(pathlib.Path('tools/rubric.wat').read_text())).decode())"
```

## Adding a package

1. Create `packages/<name>/pyproject.toml` with `hatchling`.
2. Put source under `src/vidyarthi_<name>/`.
3. Depend on `vidyarthi-core` only, plus third-party libraries.
4. Add the workspace source to the root `pyproject.toml`.
5. Add tests under `tests/`.
6. Run `uv lock`, the import checker, and the full suite.
7. Add composition to `apps/cli`, never to another feature package.
