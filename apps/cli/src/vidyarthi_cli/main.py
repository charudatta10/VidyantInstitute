"""Vidyarthi CLI - the only place where feature packages are composed.

Architecture rule: apps may import packages; feature packages may not import
one another. Keeping every cross-package workflow here preserves that rule and
gives the system one obvious entry point (section 9).

Commands:
    vidyarthi info
    vidyarthi validate [course_dir]
    vidyarthi courses [--root courses]
    vidyarthi assess --job JOB [--submission FILE] [--rubric FILE] [--outcomes FILE]
    vidyarthi serve [--root DIR] [--port 8080] [--open]
    vidyarthi keygen [--out DIR]
    vidyarthi verify --credential FILE --verify-key FILE
"""

from __future__ import annotations

import argparse
import functools
import json
import os
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Sequence

from vidyarthi_credentials.issuer import Credential, generate_keypair
from vidyarthi_credentials.verifier import verify_credential
from vidyarthi_core import SPEC_VERSION, __version__
from vidyarthi_exam.assessment import build_result_report, validate_job
from vidyarthi_mooc.course import discover_courses, validate_course_dir

DEFAULT_COURSE = "courses/cybersecurity-101"


def repo_root() -> Path:
    """Locate the repository root, or fall back to the current directory."""

    env = os.environ.get("VIDYARTHI_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    for parent in Path(__file__).resolve().parents:
        if (parent / "apps" / "web" / "index.html").is_file():
            return parent
    return Path.cwd()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vidyarthi",
        description="Vidyarthi - local-first, AI-assisted, P2P micro-learning university.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"vidyarthi {__version__} ({SPEC_VERSION})",
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("info", help="print the spec and workspace version")

    validate = subparsers.add_parser("validate", help="validate a course package")
    validate.add_argument("path", nargs="?", default=DEFAULT_COURSE)

    courses = subparsers.add_parser("courses", help="list course packages")
    courses.add_argument("--root", default="courses")

    assess = subparsers.add_parser("assess", help="run a portable assessment preview")
    assess.add_argument("--job", required=True, help="assessment job JSON")
    assess.add_argument("--submission", default="", help="submission bytes to hash")
    assess.add_argument("--rubric", default="", help="rubric JSON")
    assess.add_argument("--outcomes", default="", help="test outcomes JSON array")
    assess.add_argument("--test-version", default="tests-v1")
    assess.add_argument("--rubric-version", default="rubric-v1")
    assess.add_argument("--signing-identity", default="unauthorized-local-preview")

    serve = subparsers.add_parser("serve", help="serve the atomic HTML client")
    serve.add_argument("--root", default="", help="directory to serve")
    serve.add_argument("--port", type=int, default=8080)
    serve.add_argument("--open", action="store_true", help="open a browser")

    keygen = subparsers.add_parser("keygen", help="create an issuer keypair")
    keygen.add_argument("--out", default=".", help="output directory")

    verify = subparsers.add_parser("verify", help="verify a signed credential")
    verify.add_argument("--credential", required=True)
    verify.add_argument("--verify-key", required=True)

    return parser


def _print_errors(title: str, errors: Sequence[str]) -> None:
    print(title)
    for error in errors:
        print(f" - {error}")


def cmd_info() -> int:
    print(f"Vidyarthi {__version__} - {SPEC_VERSION}")
    print(f"workspace: {repo_root()}")
    return 0


def cmd_validate(path: str) -> int:
    errors = validate_course_dir(path)
    if errors:
        _print_errors("INVALID:", errors)
        return 1
    print(f"VALID: {path}")
    return 0


def cmd_courses(root: str) -> int:
    summaries = discover_courses(root)
    if not summaries:
        print(f"no course packages found under {root}")
        return 1
    for summary in summaries:
        print(
            f"{summary['id']}  {summary['title']}  v{summary['version']}  ({summary['path']})"
        )
    return 0


def cmd_assess(args: argparse.Namespace) -> int:
    job = json.loads(Path(args.job).read_text(encoding="utf-8"))
    errors = validate_job(job)
    if errors:
        _print_errors("INVALID JOB:", errors)
        return 1
    submission = (
        Path(args.submission).read_bytes() if args.submission else b"demo-submission"
    )
    if args.rubric:
        rubric: dict[str, Any] = json.loads(Path(args.rubric).read_text(encoding="utf-8"))
    else:
        rubric = {
            "weights": {test: 1.0 for test in job["tests"]},
            "pass_threshold": 60,
        }
    if args.outcomes:
        outcomes = json.loads(Path(args.outcomes).read_text(encoding="utf-8"))
    else:
        outcomes = [{"name": test, "passed": True} for test in job["tests"]]
    report = build_result_report(
        submission_bytes=submission,
        course_revision=job["course_revision"],
        test_version=args.test_version,
        rubric_version=args.rubric_version,
        runner=job["runner"],
        runtime_version=f"vidyarthi-cli-{__version__}",
        limits=job.get("limits"),
        test_outcomes=outcomes,
        rubric=rubric,
        signing_identity=args.signing_identity,
    )
    print(json.dumps(report.model_dump(mode="json"), indent=2))
    return 0


def _web_root(value: str) -> Path:
    return Path(value).expanduser().resolve() if value else repo_root() / "apps" / "web"


class _DevHandler(SimpleHTTPRequestHandler):
    """Static handler with no-store headers so edits show up immediately."""

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def cmd_serve(args: argparse.Namespace) -> int:
    root = _web_root(args.root)
    if not (root / "index.html").is_file():
        print(f"missing index.html under {root}")
        return 1
    handler = functools.partial(_DevHandler, directory=str(root))
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    url = f"http://127.0.0.1:{args.port}/"
    print(f"serving {root}")
    print(f"open {url}")
    if args.open:
        webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()
    return 0


def cmd_keygen(args: argparse.Namespace) -> int:
    pair = generate_keypair()
    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    verify_path = out / "issuer.verify.key"
    signing_path = out / "issuer.signing.key"
    verify_path.write_text(pair.verify_key_b64 + "\n", encoding="utf-8")
    signing_path.write_text(pair.signing_key_b64 + "\n", encoding="utf-8")
    print(f"backend : {pair.backend}")
    print(f"verify  : {verify_path}")
    print(f"signing : {signing_path}")
    print("WARNING: keep the signing key private. Never commit it or share it.")
    if pair.backend == "hmac-dev":
        print("WARNING: hmac-dev is a symmetric stdlib fallback, not Ed25519.")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    payload = json.loads(Path(args.credential).read_text(encoding="utf-8"))
    credential = Credential.model_validate(payload)
    verify_key = Path(args.verify_key).read_text(encoding="utf-8").strip()
    valid = verify_credential(credential, verify_key)
    print("VALID" if valid else "INVALID")
    return 0 if valid else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI. ``argv`` excludes the program name."""

    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if args.command in (None, "info"):
        return cmd_info()
    if args.command == "validate":
        return cmd_validate(args.path)
    if args.command == "courses":
        return cmd_courses(args.root)
    if args.command == "assess":
        return cmd_assess(args)
    if args.command == "serve":
        return cmd_serve(args)
    if args.command == "keygen":
        return cmd_keygen(args)
    if args.command == "verify":
        return cmd_verify(args)
    print(f"unknown command: {args.command!r}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
