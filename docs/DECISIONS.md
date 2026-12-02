# Vidyarthi - Decision Log

**Updated:** 2 December 2026

**Status:** Current project decisions. Earlier exploratory options are superseded where
they conflict with this page.

## 1. Product identity and scope

- **Canonical product name:** Vidyarthi.
- **Product:** a local-first, AI-assisted, peer-to-peer micro-learning university.
- **First release:** a complete micro-course that works on a phone or laptop, with an
  offline-capable web UI, portable assessment, and signed credentials.
- **Scope discipline:** the repository contains only education, assessment, credential,
  and peer-coordination behavior. It is not a wallet, exchange, DAO, or token platform.
- **AI:** bring-your-own-key (BYOK). The learner chooses a local or remote provider; local
  inference is the preferred default. AI advises and generates drafts but never confers
  authority, credit, or credentials.

## 2. Architecture

- **Atomic monorepo:** one responsibility per file, one entry point, explicit package
  boundaries.
- **Layout:** `packages/core`, `packages/mooc`, `packages/exam`,
  `packages/credentials`, `packages/p2p`; `apps/cli` is the single composition root;
  `apps/web` is the static UI.
- **Dependencies:** `core` imports nothing internal. Feature packages may import `core`
  and themselves only. Feature packages never import one another. Only apps compose
  cross-domain workflows.
- **Contracts:** strict Pydantic models at every package boundary; `extra="forbid"` by
  default. Modules are stateless: callers pass data in and receive data back.
- **Tooling:** a `uv` workspace; `pydantic` is the runtime dependency, `pynacl` is used
  for Ed25519, and `pytest` is the test runner. No mandatory Node or build step.
- **Enforcement:** `tools/check_imports.py` rejects boundary violations and
  `tools/check_atomic_html.py` rejects non-atomic UI files in CI.

## 3. Web UI

- **Atomic components:** every UI component is one complete, self-contained HTML file
  with inline CSS and JavaScript. It has no framework, CDN, remote asset, or build step.
- **Composition:** `apps/web/index.html` is the shell. It loads one component at a time in
  an iframe; each component also opens directly from disk.
- **Navigation:** components communicate with the shell through `postMessage`; they do
  not link to one another.
- **Storage:** local state uses only `vidyarthi.*` keys. Signing keys and provider API
  keys are never written to `localStorage`; the private key is kept in `sessionStorage`
  for the current browser session only.
- **Pages:** `tools/build_pages.py` copies the already-valid UI into `site/` for GitHub
  Pages. The static site hosts no learner data.

## 4. Identity and privacy

- **Identity:** a locally generated learner id plus an Ed25519 keypair. No wallet,
  proof-of-personhood, or biometric identity is required.
- **Key handling:** the private key is generated in the browser and kept in
  `sessionStorage`; the public key is stored locally. The UI never uploads keys.
- **Privacy:** records are local by default. Sharing is an explicit export or peer-sync
  action. Verification uses public keys, not a global registry.
- **Biometrics:** no biometric proctoring, face matching, keystroke profiling, or similar
  surveillance is part of assessment.

## 5. Assessment and evidence

- **Default assessment:** deterministic tests and rubrics executed in a restricted
  runner. A portable job declares course revision, submission, runner, tests, and
  resource limits.
- **Network:** default jobs deny network access; `network=true` is rejected by the
  contract.
- **Evidence:** a report records the submission hash, test and rubric versions, runner,
  runtime, outcomes, score, rationale, signing identity, and timestamp.
- **Limits of evidence:** a passing runner does not establish authorship, rubric
  validity, credit, or degree entitlement. Reports are unsigned evidence until a separate
  signing component signs them. The UI labels previews `unauthorized-local-preview`.
- **Human review:** optional and triggered by grievance or dispute. It is not routine
  surveillance.

## 6. Credentials

- **Format:** portable signed records, Ed25519 first. Verification is local and needs only
  the issuer's public key.
- **Kinds:** `community`, `institution`, and `legally-recognized`.
- **Meaning:** a cryptographically valid record proves integrity and key possession. It
  does not prove accreditation or legal recognition.
- **History:** an append-only hash-chained log. Corrections and revocations are new
  records, never edits.
- **No chain:** no blockchain, token, NFT, or smart contract is used. Peers replicate
  signed records and compare histories. Consensus is added only if a demonstrated
  governance need justifies it.

## 7. Peer coordination

- **Sync rules:** course content uses repository-history merge; discussions preserve
  identity and ordering; learner progress uses explicit event conflict rules; credentials
  are verified and never merged.
- **Roles:** seven flat, scoped roles: learner, course-author, course-reviewer,
  assessment-operator, credential-issuer, network-maintainer, and community-moderator.
- **Authority:** only `credential-issuer` may issue, and a credit policy must still
  approve the course and credential kind. XP and token holdings never grant authority.
- **Reputation:** XP measures engagement and is deliberately separate from competency.
  Competency is evidence-bound and outcome-specific.

## 8. Non-goals

- No DAO, governance token, token economy, NFT, or tradable credit.
- No blockchain in the initial release.
- No biometric proctoring or continuous surveillance.
- No central learner-data service.
- No claim that Vidyarthi credentials are automatically degrees or accredited awards.

## 9. Open questions

| # | Topic | Key question |
|---|-------|--------------|
| Q1 | Accreditation | Which external bodies, if any, recognize which credential kinds? |
| Q2 | Issuer policy | What policy fields must a community or institution issuer publish? |
| Q3 | Grievances | Who receives and decides a dispute when there is no central authority? |
| Q4 | Key recovery | How does a learner recover access without surrendering the private key? |
| Q5 | Cross-community recognition | Which evidence and issuer keys do peers accept by default? |
| Q6 | Runner hardening | Which sandbox and resource limits are mandatory for untrusted submissions? |
| Q7 | Content review | When is human review required before a course revision is published? |
| Q8 | Interoperability | Which external standards should the course, assessment, and credential formats track? |
| Q9 | Sync transport | Which peer transport is the first supported option after local files? |
| Q10 | Retention | How long are local evidence and grievance records kept, and who controls deletion? |
