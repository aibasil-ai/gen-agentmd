#!/usr/bin/env python3
"""Generate an AGENTS.md file using the OpenAI Responses API."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agents_generator import DEFAULT_PROVIDER, generate_agents_md, write_agents_md


DEFAULT_OUTPUT = "AGENTS.md"


def _read_prompt(args: argparse.Namespace) -> str:
    if args.prompt:
        return args.prompt.strip()

    if not sys.stdin.isatty():
        return sys.stdin.read().strip()

    try:
        return input("Short prompt describing your project and preferences: ").strip()
    except EOFError:
        return ""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate an AGENTS.md file using OpenAI Responses API."
    )
    parser.add_argument(
        "-p",
        "--prompt",
        help="Short prompt describing project context and preferences.",
    )
    parser.add_argument(
        "-m",
        "--model",
        help="Model to use (default depends on provider).",
    )
    parser.add_argument(
        "--provider",
        default=DEFAULT_PROVIDER,
        help=f"Provider to use (default: {DEFAULT_PROVIDER}).",
    )
    parser.add_argument(
        "--api-key",
        help="API key override (uses provider-specific environment variable if omitted).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"Output path (default: {DEFAULT_OUTPUT}).",
    )
    parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print output to stdout instead of writing a file.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite output file if it already exists.",
    )
    args = parser.parse_args()

    prompt = _read_prompt(args)
    if not prompt:
        print("Prompt is required.", file=sys.stderr)
        return 2

    try:
        content = generate_agents_md(
            prompt,
            model=args.model,
            api_key=args.api_key,
            provider=args.provider,
        )
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.stdout:
        print(content)
        return 0

    try:
        write_agents_md(Path(args.output), content, args.force)
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
