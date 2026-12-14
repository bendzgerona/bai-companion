"""Hydrogen Agentic QA Team (flash_lite parallel pre-release review workflow).

Run via Antigravity `run_workflow(ScriptPath=..., Cwd=...)`.
Spawns 4 lightweight `flash_lite` read-only QA agents in parallel, then synthesizes
a release go/no-go verdict.
"""

import json
import os

REPO_ROOT = os.getcwd()

FINDING_SCHEMA = {
    "type": "object",
    "properties": {
        "area": {"type": "string"},
        "status": {"type": "string", "enum": ["pass", "warn", "fail"]},
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"type": "string", "enum": ["blocker", "warning", "nit"]},
                    "file": {"type": "string"},
                    "detail": {"type": "string"},
                },
                "required": ["severity", "file", "detail"],
            },
        },
        "summary": {"type": "string"},
    },
    "required": ["area", "status", "issues", "summary"],
}

ANGLES = [
    (
        "Portability Auditor",
        "portability",
        "Inspect bai_companion/*.py, bin/*, templates/*.tmpl, and pyproject.toml. "
        "Check for any hardcoded OS/Termux paths, non-POSIX sh syntax, or third-party dependencies outside Python 3.11+ stdlib.",
    ),
    (
        "Packaging Reviewer",
        "packaging",
        "Inspect pyproject.toml, bin/bai-companion, bin/lightflow, and templates/*.tmpl. "
        "Check whether `pip install .` / `python -m build` will correctly include templates/ and expose `bai-companion` cleanly.",
    ),
    (
        "Lightflow Gate Auditor",
        "lightflow_gates",
        "Inspect templates/lightflow.yaml.tmpl and lightflow/visualizer.py. "
        "Verify strict_expressions, has(...) guards, JSON schemas (additionalProperties: false), and whether the visualizer stub breaks any CLI path.",
    ),
    (
        "Security & Scope Auditor",
        "security_scope",
        "Inspect bai_companion/ai.py, bai_companion/builder.py, and templates/AGENTS.md.tmpl. "
        "Check secret handling (KILO_API_KEY, CONTEXT7_API_KEY), shell-injection risks in man_pages/hooks, and read-only scope enforcement.",
    ),
]

phase("Hydrogen QA fan-out (flash_lite)")
reports = await parallel(
    ANGLES,
    lambda item: agent(
        f"{item[0]}\n\nTarget repository root: {REPO_ROOT}\n\n{item[2]}\n\n"
        f"Inspect ONLY files under {REPO_ROOT}. Return concise, concrete findings.",
        schema=FINDING_SCHEMA,
        role=item[0],
        type_name="research",
        model="flash_lite",
    ),
)

phase("Release verdict")
blockers = [
    (r["area"], i)
    for r in reports
    for i in r["issues"]
    if i["severity"] == "blocker"
]
verdict = {
    "release_ready": len(blockers) == 0 and all(r["status"] != "fail" for r in reports),
    "blocker_count": len(blockers),
    "reports": reports,
}
log("Release ready:", verdict["release_ready"], "| Blockers:", verdict["blocker_count"])
print(json.dumps(verdict, indent=2))
