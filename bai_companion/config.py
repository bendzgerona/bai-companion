"""TOML config loader for bai-companion (Python 3.11+ stdlib tomllib)."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

DEFAULT_GATEWAY = "https://api.kilo.ai/api/gateway/chat/completions"
DEFAULT_MODEL = "kilo-auto/free"


def load_config(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        raise FileNotFoundError(f"Config not found: {config_path}")
    raw = tomllib.loads(config_path.read_text(encoding="utf-8"))

    agent = raw.get("agent") or {}
    sources = raw.get("sources") or {}
    hooks = raw.get("hooks") or {}

    return {
        "config_path": config_path.resolve(),
        "root_dir": config_path.resolve().parent,
        "out_dir": config_path.resolve().parent / ".companion",
        "agent": {
            "name": str(agent.get("name") or "companion"),
            "purpose": str(agent.get("purpose") or "Scoped companion agent"),
            "gateway": str(agent.get("gateway") or DEFAULT_GATEWAY),
            "model": str(agent.get("model") or DEFAULT_MODEL),
        },
        "sources": {
            "git_repos": list(sources.get("git_repos") or []),
            "man_pages": list(sources.get("man_pages") or []),
            "ctx7": list(sources.get("ctx7") or []),
        },
        "hooks": {
            "pre_build": str(hooks.get("pre_build") or ""),
            "post_build": str(hooks.get("post_build") or ""),
            "pre_gate": str(hooks.get("pre_gate") or ""),
            "post_gate": str(hooks.get("post_gate") or ""),
        },
    }
