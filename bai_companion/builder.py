"""Build step: fetch git_repos, man_pages, ctx7 docs, run hooks, and render templates."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from string import Template
from typing import Any

PKG_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = PKG_ROOT / "templates"


def _run_hook(label: str, cmd: str, cwd: Path) -> None:
    if not cmd.strip():
        return
    print(f"[bai-companion] running hook {label}: {cmd}")
    subprocess.run(["/bin/sh", "-c", cmd], cwd=str(cwd), check=True)


def _slug(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", text).strip("_") or "item"


def _fetch_git_repos(repos: list[dict[str, Any]], dest_root: Path) -> list[tuple[str, str]]:
    dest_root.mkdir(parents=True, exist_ok=True)
    sections: list[tuple[str, str]] = []
    for entry in repos:
        url = str(entry["url"])
        name = str(entry.get("name") or _slug(url.rstrip("/").split("/")[-1].removesuffix(".git")))
        includes = list(entry.get("include") or ["README.md", "AGENTS.md"])
        repo_dir = dest_root / name
        if (repo_dir / ".git").exists():
            subprocess.run(["git", "-C", str(repo_dir), "pull", "--ff-only", "-q"], check=False)
        else:
            if repo_dir.exists():
                shutil.rmtree(repo_dir)
            subprocess.run(["git", "clone", "--depth", "1", "-q", url, str(repo_dir)], check=True)
        for pattern in includes:
            matched = sorted(repo_dir.glob(pattern))
            for f in matched:
                if f.is_file():
                    rel = f.relative_to(repo_dir)
                    sections.append((f"git:{name}/{rel}", f.read_text(encoding="utf-8", errors="replace")))
    return sections


def _fetch_man_pages(pages: list[str], dest_root: Path, max_chars: int = 8000) -> list[tuple[str, str]]:
    dest_root.mkdir(parents=True, exist_ok=True)
    sections: list[tuple[str, str]] = []
    for page in pages:
        out_file = dest_root / f"{_slug(page)}.txt"
        env = os.environ.copy()
        env["MANWIDTH"] = "100"
        proc = subprocess.run(
            ["man", "-P", "cat", page],
            env=env,
            capture_output=True,
            text=True,
        )
        text = re.sub(r".\x08", "", proc.stdout).strip()
        if not text:
            # Fallback to --help if man page isn't installed
            try:
                h = subprocess.run([page, "--help"], capture_output=True, text=True)
                text = (h.stdout or h.stderr).strip()
            except FileNotFoundError:
                text = ""
        if text:
            clipped = text[:max_chars]
            out_file.write_text(clipped, encoding="utf-8")
            sections.append((f"man:{page}", clipped))
    return sections


def _fetch_ctx7(items: list[dict[str, Any]], dest_root: Path) -> list[tuple[str, str]]:
    dest_root.mkdir(parents=True, exist_ok=True)
    sections: list[tuple[str, str]] = []
    for entry in items:
        lib = str(entry["library"]).strip("/")
        query = str(entry.get("query") or "")
        max_chars = int(entry.get("max_chars") or 4000)
        out_file = dest_root / f"{_slug(lib)}.txt"

        qs = urllib.parse.urlencode({"topic": query, "tokens": max(500, max_chars // 4)})
        url = f"https://context7.com/api/v1/{lib}?{qs}"
        headers = {"User-Agent": "bai-companion/0.1"}
        api_key = os.environ.get("CONTEXT7_API_KEY", "").strip()
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        text = ""
        try:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=15) as resp:
                text = resp.read().decode("utf-8", errors="replace").strip()
        except urllib.error.URLError as exc:
            text = f"[ctx7 fetch skipped: {exc}]"

        if text:
            clipped = text[:max_chars]
            out_file.write_text(clipped, encoding="utf-8")
            sections.append((f"ctx7:/{lib} ({query})", clipped))
    return sections


def _render_template(name: str, mapping: dict[str, str], dest: Path) -> None:
    tmpl = Template((TEMPLATES_DIR / name).read_text(encoding="utf-8"))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(tmpl.safe_substitute(mapping), encoding="utf-8")


def build_companion(cfg: dict[str, Any]) -> dict[str, Any]:
    """Execute the full build step: hooks, source fetches, context bundle, and templates."""
    root_dir: Path = cfg["root_dir"]
    out_dir: Path = cfg["out_dir"]
    sources_dir = out_dir / "sources"
    context_dir = out_dir / "context"
    workflow_dir = out_dir / "workflow"
    context_dir.mkdir(parents=True, exist_ok=True)
    workflow_dir.mkdir(parents=True, exist_ok=True)

    _run_hook("pre_build", cfg["hooks"]["pre_build"], root_dir)

    sections: list[tuple[str, str]] = []
    sections.extend(_fetch_git_repos(cfg["sources"]["git_repos"], sources_dir / "git"))
    sections.extend(_fetch_man_pages(cfg["sources"]["man_pages"], sources_dir / "man"))
    sections.extend(_fetch_ctx7(cfg["sources"]["ctx7"], sources_dir / "ctx7"))

    bundle_parts = [f"# {title}\n\n{body.strip()}" for title, body in sections]
    bundle_path = context_dir / "bundle.md"
    bundle_path.write_text("\n\n---\n\n".join(bundle_parts) + "\n", encoding="utf-8")

    mapping = {
        "AGENT_NAME": cfg["agent"]["name"],
        "AGENT_PURPOSE": cfg["agent"]["purpose"],
        "DEFAULT_MODEL": cfg["agent"]["model"],
        "DEFAULT_GATEWAY": cfg["agent"]["gateway"],
        "PRE_GATE_HOOK": cfg["hooks"]["pre_gate"] or "true",
        "POST_GATE_HOOK": cfg["hooks"]["post_gate"] or "true",
        "SOURCE_LIST": ", ".join(title for title, _ in sections) or "none",
    }

    agents_out = out_dir / "AGENTS.md"
    lightflow_out = workflow_dir / "lightflow.yaml"
    _render_template("AGENTS.md.tmpl", mapping, agents_out)
    _render_template("lightflow.yaml.tmpl", mapping, lightflow_out)

    _run_hook("post_build", cfg["hooks"]["post_build"], root_dir)

    return {
        "bundle": str(bundle_path),
        "agents_md": str(agents_out),
        "lightflow_yaml": str(lightflow_out),
        "sources_count": len(sections),
        "sources": [title for title, _ in sections],
    }
