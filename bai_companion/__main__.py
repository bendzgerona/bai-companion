"""CLI entrypoint for bai-companion."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from bai_companion.ai import run_ai
from bai_companion.builder import build_companion
from bai_companion.config import load_config

PKG_ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bai-companion",
        description="Config-driven scoped companion agent builder (git docs + man + ctx7 + Lightflow gates + Kilo AI).",
    )
    parser.add_argument(
        "-c",
        "--config",
        default="companion.toml",
        help="Path to companion.toml (default: ./companion.toml)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("build", help="Fetch git_repos/man_pages/ctx7, run hooks, and render .companion/ bundle & templates")

    p_ai = sub.add_parser("ai", help="Run the scoped Kilo Gateway walkthrough (default: kilo-auto/free)")
    p_ai.add_argument("-m", "--model", default=None, help="Override model ID (default from companion.toml)")
    p_ai.add_argument("question", nargs="*", help="One-shot question (omit for interactive walkthrough)")

    p_wf = sub.add_parser("workflow", help="Forward args to bundled ./bin/lightflow against .companion/workflow/lightflow.yaml")
    p_wf.add_argument("args", nargs=argparse.REMAINDER, help="Arguments for lightflow (e.g. start --log_id=run1)")

    ns = parser.parse_args(argv)
    cfg = load_config(Path(ns.config))

    if ns.command == "build":
        res = build_companion(cfg)
        print(json.dumps(res, indent=2))
        return 0

    if ns.command == "ai":
        q = " ".join(ns.question).strip() or None
        return run_ai(cfg, question=q, model_override=ns.model)

    if ns.command == "workflow":
        lf_bin = PKG_ROOT / "bin" / "lightflow"
        lf_yaml = cfg["out_dir"] / "workflow" / "lightflow.yaml"
        wf_args = list(ns.args)
        if wf_args and wf_args[0] == "--":
            wf_args = wf_args[1:]
        if not wf_args:
            wf_args = ["--help"]
        elif wf_args[0] == "start" and not any(a.startswith("--lightflow") for a in wf_args):
            wf_args.insert(1, f"--lightflow={lf_yaml}")
        os.execv(str(lf_bin), [str(lf_bin), *wf_args])

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
