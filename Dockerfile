# Vidyarthi - local validation image (optional; deployments are local-first).
FROM python:3.13-slim

RUN pip install --no-cache-dir uv

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY packages ./packages
COPY apps/cli ./apps/cli
COPY apps/web ./apps/web
COPY courses ./courses
COPY schemas ./schemas
COPY tools ./tools

RUN uv sync --all-packages --frozen \
 && uv run vidyarthi validate courses/cybersecurity-101 \
 && uv run python tools/check_imports.py \
 && uv run python tools/check_atomic_html.py

EXPOSE 8080

CMD ["uv", "run", "vidyarthi", "serve", "--root", "apps/web", "--port", "8080"]
