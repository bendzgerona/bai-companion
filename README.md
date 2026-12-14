# bai-companion

Config-driven, zero-dependency (`tomllib` + `string.Template` + `urllib.request`) builder for sharp, repo-scoped companion agents on Termux — combining:

- **Declarative `companion.toml`**: specify `git_repos` to shallow-clone, `man_pages` to dump, `ctx7` docs to cache, and `pre_build` / `post_build` / `pre_gate` / `post_gate` hooks.
- **Templated agent + Lightflow DAG**: `./bin/bai-companion build` produces `.companion/context/bundle.md`, `.companion/AGENTS.md`, and `.companion/workflow/lightflow.yaml` (`strict_expressions: true`, `operator_action` gates).
- **Bundled minimal Lightflow runner**: `./bin/lightflow` / `./bin/bai-companion workflow ...` (Python-only runtime, Termux `$TMPDIR`-safe).
- **Scoped Kilo AI walkthrough**: `./bin/bai-companion ai` loads **only** `.companion/` (no filesystem wandering) and defaults to Kilo Gateway `kilo-auto/free` via stdlib `urllib.request`.

## Quickstart

```sh
# 1. Build context bundle, run hooks, and render AGENTS.md + lightflow.yaml
./bin/bai-companion build

# 2. Start the Lightflow gate workflow (suspends with exit 2 at the intake gate)
./bin/bai-companion workflow start --log_id=run1

# 3. Ask the scoped Kilo AI companion (default: kilo-auto/free, no API key needed)
./bin/bai-companion ai "Give the exact lightflow start and resume commands to bootstrap Debian trixie with proot"
```
