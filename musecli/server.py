"""Local MCP stdio adapter. No network listener; generation is opt-in."""

import json
import os
import subprocess
import sys

from mcp.server.fastmcp import FastMCP

from .cli import valid, validate

app = FastMCP("MuseCLI")


def run(*args, spec=None):
    profile = os.getenv("MUSECLI_PROFILE")
    options = ["--profile", valid(profile)] if profile else []
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            "from musecli.cli import entry; entry()",
            *args,
            *options,
        ],
        input=json.dumps(spec) if spec else "",
        capture_output=True,
        encoding="utf-8",
        env=dict(os.environ, PYTHONUTF8="1"),
        check=False,
        timeout=480,
    )
    if result.returncode:
        raise RuntimeError(
            "MuseCLI failed. Check local status before retrying; do not resubmit automatically."
        )
    return json.loads(result.stdout)


@app.tool()
def plan(spec: dict) -> dict:
    """Validate a shot list offline. Does not open Chrome or submit jobs."""
    return run("plan", spec=validate(spec))


@app.tool()
def status(job: str) -> dict:
    """Read local job progress without prompts or session data."""
    return run("status", valid(job))


@app.tool()
def probe() -> dict:
    """Check the selected Muse Web profile without sending a message."""
    return run("probe")


if os.getenv("MUSECLI_ALLOW_GENERATION") == "1":

    @app.tool()
    def generate(spec: dict) -> dict:
        """Submit up to one request on this account. Requires user approval. No local file uploads."""
        validate(spec)
        if any("ref" in shot for shot in spec["shots"]):
            raise ValueError("Local uploads disabled over MCP")
        return run("batch", "--limit", "1", spec=spec)


def main():
    app.run(transport="stdio")
