# bai-companion

OS-agnostic, zero-dependency (`tomllib` + `string.Template` + `urllib.request`) builder for sharp, repo-scoped companion agents on Linux, macOS, or Termux.

- **Declarative `companion.toml`**: configure `git_repos` to shallow-clone, `man_pages` to dump, pure-Python `ctx7` docs to fetch (`https://context7.com/api/v1/...`), and `pre_build` / `post_build` / `pre_gate` / `post_gate` hooks.
- **Build-step ready (`pyproject.toml`)**: pure Python 3.11+ with zero third-party dependencies (`pip install .`, `python -m build`, or run directly via `./bin/bai-companion`).
- **Templated agent + Lightflow DAG**: `bai-companion build` produces `.companion/context/bundle.md`, `.companion/AGENTS.md`, and `.companion/workflow/lightflow.yaml` (`intent` → `build` → `execute`, `strict_expressions: true`).
- **Scoped read-only Kilo AI walkthrough**: `bai-companion ai` loads **only** `.companion/` and defaults to Kilo Gateway `kilo-auto/free` via stdlib `urllib.request`.

## Quickstart

```sh
# 1. Build context bundle, run hooks, and render .companion/ templates
./bin/bai-companion build

# 2. Start the Lightflow gate workflow (suspends at the intake gate with exit 2)
./bin/bai-companion workflow start --log_id=run1

# 3. Ask the scoped Kilo AI companion (default: kilo-auto/free, no API key needed)
./bin/bai-companion ai "Walk me through the build and execute gates"
```

## Build / Install as a Python Package

```sh
pip install .
# or build wheel/sdist:
python3 -m build
```
