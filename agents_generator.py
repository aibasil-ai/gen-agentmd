#!/usr/bin/env python3
"""Shared helpers for generating AGENTS.md via OpenAI Responses API."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional


DEFAULT_MODEL_OPENAI = os.environ.get("OPENAI_MODEL", "gpt-4o")
DEFAULT_MODEL_GEMINI = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
DEFAULT_PROVIDER = "openai"

BASE_INSTRUCTIONS = (
    "You are to write a single Markdown file named AGENTS.md for a software repository.\n"
    "Output ONLY the file content (no code fences, no explanations).\n"
    "Be concise and practical. Use clear section headers and bullet lists.\n"
    "Include sections for: Purpose, Project Context, Coding Conventions, "
    "Testing & Verification, Tooling, Security/Secrets, and PR/Review Expectations.\n"
    "If the user specifies a language or style, follow it. Otherwise, mirror the user's language.\n"
    "Avoid placeholders like TODO. Provide reasonable defaults where unspecified.\n"
)


def strip_code_fences(text: str) -> str:
    """Remove a single enclosing Markdown code fence, if present."""
    stripped = text.strip()
    if stripped.startswith("```") and stripped.endswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 3 and lines[0].startswith("```") and lines[-1].startswith("```"):
            return "\n".join(lines[1:-1]).strip()
    return stripped


def _load_openai_client(api_key: Optional[str] = None):
    try:
        from openai import OpenAI  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on environment
        raise RuntimeError(
            "Missing dependency: openai. Install with `pip install -r requirements.txt`."
        ) from exc

    resolved_key = (api_key or "").strip() or os.environ.get("OPENAI_API_KEY")
    if not resolved_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is required.")

    return OpenAI(api_key=resolved_key)


def _load_gemini_client(api_key: Optional[str] = None):
    try:
        from google import genai  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on environment
        raise RuntimeError(
            "Missing dependency: google-genai. Install with `pip install -r requirements.txt`."
        ) from exc

    resolved_key = (api_key or "").strip() or os.environ.get("GEMINI_API_KEY")
    if not resolved_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is required.")

    return genai.Client(api_key=resolved_key)


def generate_agents_md(
    prompt: str,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    provider: str = DEFAULT_PROVIDER,
) -> str:
    if not prompt.strip():
        raise ValueError("Prompt is required.")

    provider_key = (provider or DEFAULT_PROVIDER).strip().lower()
    if provider_key in {"openai", "responses"}:
        client = _load_openai_client(api_key)
        response = client.responses.create(
            model=model or DEFAULT_MODEL_OPENAI,
            instructions=BASE_INSTRUCTIONS,
            input=prompt.strip(),
        )
        text = strip_code_fences(response.output_text or "")
        if not text:
            raise RuntimeError("Model returned empty output.")
        return text

    if provider_key in {"gemini", "google"}:
        client = _load_gemini_client(api_key)
        try:
            from google.genai import types  # type: ignore
        except Exception as exc:  # pragma: no cover - depends on environment
            raise RuntimeError(
                "Missing dependency: google-genai. Install with `pip install -r requirements.txt`."
            ) from exc

        response = client.models.generate_content(
            model=model or DEFAULT_MODEL_GEMINI,
            contents=prompt.strip(),
            config=types.GenerateContentConfig(system_instruction=BASE_INSTRUCTIONS),
        )
        text_value = getattr(response, "text", "")
        if callable(text_value):
            text_value = text_value()
        text = strip_code_fences(str(text_value or ""))
        if not text:
            raise RuntimeError("Model returned empty output.")
        return text

    raise ValueError(f"Unsupported provider: {provider}")


def write_agents_md(path: Path, content: str, force: bool = False) -> None:
    if path.exists() and not force:
        raise FileExistsError(
            f"Refusing to overwrite existing file: {path}. Use --force to overwrite."
        )

    path.write_text(content.rstrip() + "\n", encoding="utf-8")
