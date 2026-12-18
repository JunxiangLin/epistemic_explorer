"""Thin wrapper around the Claude Code CLI in headless (-p) mode.

Uses whatever account `claude` is logged into, so no API key is needed.
Responses are cached on disk so re-running a claim (or the eval) doesn't
burn through usage, and so results stay reproducible.
"""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CLAUDE = shutil.which("claude") or "claude"
CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache" / "llm"

# Run from an empty folder so the CLI doesn't pick up a CLAUDE.md or
# project settings from wherever the app happens to be launched.
_WORKDIR = Path(tempfile.gettempdir()) / "epistemic-explorer-cwd"
_WORKDIR.mkdir(exist_ok=True)


class LLMError(RuntimeError):
    pass


def _cache_key(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(json.dumps(p, sort_keys=True).encode())
    return h.hexdigest()[:24]


def ask(prompt, schema=None, model="sonnet", tools=None, system=None,
        timeout=420, use_cache=True, retries=2):
    """Send one prompt and return the parsed structured output (or text).

    tools: list of built-in tool names to allow, e.g. ["WebSearch"].
    """
    tools = tools or []
    key = _cache_key(prompt, schema, model, tools, system)
    cache_file = CACHE_DIR / f"{key}.json"
    if use_cache and cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    cmd = [
        CLAUDE, "-p",
        "--output-format", "json",
        "--model", model,
        "--no-session-persistence",
        "--strict-mcp-config",
        "--setting-sources", "",
        "--tools", ",".join(tools),
    ]
    if tools:
        cmd += ["--allowedTools", ",".join(tools)]
    if system:
        cmd += ["--system-prompt", system]
    if schema:
        cmd += ["--json-schema", json.dumps(schema)]

    last_err = None
    for _ in range(retries + 1):
        try:
            proc = subprocess.run(
                cmd, input=prompt, capture_output=True, text=True,
                encoding="utf-8", timeout=timeout, cwd=_WORKDIR,
                env={**os.environ, "NO_COLOR": "1"},
            )
        except subprocess.TimeoutExpired:
            last_err = "timed out"
            continue
        try:
            out = json.loads(proc.stdout)
        except json.JSONDecodeError:
            last_err = (proc.stderr or proc.stdout)[:500]
            continue
        if out.get("is_error"):
            last_err = out.get("result", "unknown error")
            # auth problems won't fix themselves on retry
            if "authenticate" in str(last_err).lower():
                break
            continue

        result = out.get("structured_output") if schema else out.get("result")
        if schema and result is None:
            last_err = "no structured output returned"
            continue

        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(result), encoding="utf-8")
        return result

    raise LLMError(f"claude call failed: {last_err}")
