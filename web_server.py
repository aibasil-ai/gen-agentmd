#!/usr/bin/env python3
"""Minimal web UI server for generating AGENTS.md."""

from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

from agents_generator import DEFAULT_PROVIDER, generate_agents_md, write_agents_md


WEB_DIR = Path(__file__).parent / "web"


def _sanitize_output_filename(raw_name: str) -> Path:
    name = (raw_name or "AGENTS.md").strip()
    if not name or name in {".", ".."}:
        name = "AGENTS.md"
    safe_name = Path(name).name
    return Path.cwd() / safe_name


def _send_json(handler: SimpleHTTPRequestHandler, status: int, payload: Dict[str, Any]) -> None:
    body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def _humanize_error(exc: Exception) -> str:
    message = str(exc)
    if "OPENAI_API_KEY" in message:
        return "未提供 API 金鑰，請在介面輸入或設定 OPENAI_API_KEY。"
    if "GEMINI_API_KEY" in message:
        return "未提供 API 金鑰，請在介面輸入或設定 GEMINI_API_KEY。"
    if "Missing dependency: openai" in message:
        return "缺少 openai 套件，請先安裝 requirements.txt。"
    if "Missing dependency: google-genai" in message:
        return "缺少 google-genai 套件，請先安裝 requirements.txt。"
    if "Model returned empty output" in message:
        return "模型沒有產生內容，請再試一次。"
    if "Prompt is required" in message:
        return "請輸入提示內容。"
    if "Refusing to overwrite existing file" in message:
        return "檔案已存在，請勾選覆寫或更換檔名。"
    if "Unsupported provider" in message:
        return "不支援的供應商，請選擇 OpenAI 或 Gemini。"
    return f"伺服器發生錯誤：{message}"


class AppHandler(SimpleHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802 - required by BaseHTTPRequestHandler
        if self.path != "/api/generate":
            _send_json(self, HTTPStatus.NOT_FOUND, {"ok": False, "error": "找不到路由。"})
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length) if length > 0 else b""
        try:
            data = json.loads(raw_body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            _send_json(
                self,
                HTTPStatus.BAD_REQUEST,
                {"ok": False, "error": "JSON 格式錯誤。"},
            )
            return

        prompt = str(data.get("prompt", "")).strip()
        if not prompt:
            _send_json(
                self,
                HTTPStatus.BAD_REQUEST,
                {"ok": False, "error": "請輸入提示內容。"},
            )
            return

        model = str(data.get("model") or "").strip() or None
        api_key = str(data.get("api_key") or "").strip() or None
        provider = str(data.get("provider") or DEFAULT_PROVIDER).strip().lower()
        write_file = bool(data.get("write_file", True))
        force = bool(data.get("force", False))
        output_path = _sanitize_output_filename(str(data.get("output", "AGENTS.md")))

        try:
            content = generate_agents_md(
                prompt,
                model=model,
                api_key=api_key,
                provider=provider,
            )
            if write_file:
                write_agents_md(output_path, content, force=force)
        except FileExistsError as exc:
            _send_json(
                self, HTTPStatus.CONFLICT, {"ok": False, "error": _humanize_error(exc)}
            )
            return
        except Exception as exc:
            _send_json(
                self,
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"ok": False, "error": _humanize_error(exc)},
            )
            return

        _send_json(
            self,
            HTTPStatus.OK,
            {
                "ok": True,
                "content": content,
                "wrote_file": write_file,
                "path": str(output_path) if write_file else None,
            },
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a web UI for generating AGENTS.md.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8787, help="Bind port (default: 8787).")
    args = parser.parse_args()

    if not WEB_DIR.exists():
        raise SystemExit(f"Missing web assets directory: {WEB_DIR}")

    handler = lambda *handler_args, **handler_kwargs: AppHandler(  # noqa: E731
        *handler_args, directory=str(WEB_DIR), **handler_kwargs
    )
    httpd = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Serving on http://{args.host}:{args.port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
