// Pipelight pipeline - Vidyarthi section 5 (TypeScript, Pipelight v2+).
// Enforces the monorepo boundaries, checks the atomic UI, validates the sample
// course, then runs the portable assessment preview. The application contract
// lives in packages/exam; apps/cli is the composition root.
import { pipeline, step } from "pipelight";

pipeline("vidyarthi-check", {
  triggers: [{ branches: ["main"] }],
  steps: [
    step("imports", { run: "uv run python tools/check_imports.py" }),
    step("atomic-html", { run: "uv run python tools/check_atomic_html.py" }),
    step("validate-course", { run: "uv run vidyarthi validate courses/cybersecurity-101" }),
    step("test", { run: "uv run pytest -q" }),
    step("run-assessment", {
      run:
        "uv run vidyarthi assess --job courses/cybersecurity-101/assessments/tests/basic.json",
    }),
  ],
});
