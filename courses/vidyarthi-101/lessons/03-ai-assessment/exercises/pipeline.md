# Exercise — run the assessment pipeline

1. Run `uv run vidyarthi assess --job courses/vidyarthi-101/assessments/tests/basic.json`
   and inspect the JSON report: find `limits.network`, `grading_rationale`,
   and `signing_identity`.
2. Explain why `signing_identity` reads `unauthorized-local-preview` — which
   pipeline stage (§5.2) is missing, and who performs it?
3. In `apps/web/components/tutor.html`, open §3 (BYOK) and describe what happens to the
   key field when you save the provider for the session.
