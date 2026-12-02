# Vidyarthi atomic web UI

Every file in `components/` is a complete, self-contained HTML document:

- one component per file
- inline CSS and inline JavaScript only
- no frameworks, CDNs, build step, fonts, or network assets
- works when opened directly or served by `vidyarthi serve`
- persists only local data under the `vidyarthi.*` keys (localStorage, plus
  sessionStorage for secrets)
- talks to the shell with `postMessage` (same origin)

`index.html` is the composition root. It renders navigation and loads one
component at a time in an iframe, so each component stays independently usable.

## Messages

Components send:

```js
parent.postMessage({ source: "vidyarthi", type: "navigate", payload: { target: "quiz" } }, "*");
parent.postMessage({ source: "vidyarthi", type: "toast", payload: { message: "Saved" } }, "*");
parent.postMessage({ source: "vidyarthi", type: "theme", payload: { theme: "dark" } }, "*");
```

The shell also accepts `target`, `message`, and `theme` at the top level for
hand-written components.

The shell sends theme updates:

```js
{ source: "vidyarthi", type: "theme", theme: "light" | "dark" | "auto" }
```

## Local keys

| Key | Owner | Purpose |
| --- | --- | --- |
| `vidyarthi.theme` | shell/settings | `auto`, `light`, or `dark` |
| `vidyarthi.profile` | profile | learner id, display name, public key |
| `vidyarthi.keyBackend` | profile | key backend marker (**sessionStorage**) |
| `vidyarthi.signingKey` | profile | private key in **sessionStorage** only |
| `vidyarthi.catalog` | catalog | imported course manifests |
| `vidyarthi.activeCourse` | catalog/lesson | selected course |
| `vidyarthi.progress` | lesson | lesson completion events |
| `vidyarthi.xp` | quiz/reputation | engagement points (never competency) |
| `vidyarthi.attempts` | quiz | per-question attempts |
| `vidyarthi.quizState` | quiz | in-progress answers |
| `vidyarthi.competency` | quiz/reputation | evidence-bound outcome scores |
| `vidyarthi.provider` | tutor | BYOK config without the API key |
| `vidyarthi.providerKey` | tutor | API key in **sessionStorage** only |
| `vidyarthi.tutorLog` | tutor | redacted local conversation log |
| `vidyarthi.reports` | assessment | unsigned assessment reports |
| `vidyarthi.credentials` | credential issue | signed credentials |
| `vidyarthi.reputationLog` | reputation | peer contribution ledger |
| `vidyarthi.activity` | reputation | activity days for streaks |

## Adding a component

1. Copy an existing component and keep the `@component` contract comment.
2. Use inline CSS and inline JavaScript only.
3. Persist only under `vidyarthi.*`; never persist provider API keys.
4. Send `navigate` messages instead of linking to another component.
5. Run `uv run python tools/check_atomic_html.py`.
6. Add the component to `COMPONENTS` in `index.html`.
