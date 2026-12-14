"""Zero-dep Kilo Gateway AI runner (stdlib urllib.request) grounded ONLY in .companion/."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def _load_scoped_context(out_dir: Path) -> str:
    parts: list[str] = []
    for rel in ("AGENTS.md", "workflow/lightflow.yaml", "context/bundle.md"):
        p = out_dir / rel
        if p.exists():
            parts.append(f"=== {rel} ===\n{p.read_text(encoding='utf-8', errors='replace')}")
    if not parts:
        raise RuntimeError(f"No built companion context found in {out_dir}. Run `./bin/bai-companion build` first.")
    return "\n\n".join(parts)


def ask_kilo(url: str, model: str, messages: list[dict[str, str]]) -> tuple[str, str, dict[str, Any]]:
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "bai-companion/0.1",
    }
    api_key = os.environ.get("KILO_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(
        url,
        data=json.dumps({"model": model, "messages": messages}).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    routed = str(data.get("model") or model)
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    return routed, content, usage


def run_ai(cfg: dict[str, Any], question: str | None = None, model_override: str | None = None) -> int:
    url = os.environ.get("KILO_API_URL") or cfg["agent"]["gateway"]
    model = model_override or os.environ.get("KILO_MODEL") or cfg["agent"]["model"]
    context = _load_scoped_context(cfg["out_dir"])

    system_prompt = (
        f"You are {cfg['agent']['name']}: {cfg['agent']['purpose']}. "
        "Stay strictly scoped to the built companion context, Lightflow gates, and hooks below. "
        "You are a read-only guide: do NOT write files, invent files, generate visualizations, or wander outside the documented workflow. "
        "Return concise, exact commands and JSON payloads.\n\n"
        f"{context}"
    )
    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]

    if question:
        messages.append({"role": "user", "content": question})
        try:
            routed, reply, usage = ask_kilo(url, model, messages)
        except urllib.error.URLError as exc:
            print(f"Kilo gateway request failed: {exc}", file=sys.stderr)
            return 1
        print(f"[{model} -> {routed} | cost={usage.get('cost', 0)}]\n{reply}")
        return 0

    print(f"bai-companion AI ({cfg['agent']['name']} | {model}). Type 'exit' or Ctrl-D to quit.\n")
    messages.append(
        {
            "role": "user",
            "content": "Start a brief walkthrough: ask for my intent, engine, suite, and target name per the Lightflow intake gate.",
        }
    )
    routed, reply, _ = ask_kilo(url, model, messages)
    messages.append({"role": "assistant", "content": reply})
    print(f"[{model} -> {routed}]\n{reply}\n")

    while True:
        try:
            user_in = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not user_in:
            continue
        if user_in.lower() in ("exit", "quit", "q"):
            return 0
        messages.append({"role": "user", "content": user_in})
        try:
            routed, reply, _ = ask_kilo(url, model, messages)
        except urllib.error.URLError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            messages.pop()
            continue
        messages.append({"role": "assistant", "content": reply})
        print(f"\n[{routed}]\n{reply}\n")
