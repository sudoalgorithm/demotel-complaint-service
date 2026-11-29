#!/usr/bin/env python3
"""Shortcut for the dependency map. The real script lives in the dev-dependency-map skill:
.claude/skills/dev-dependency-map/scripts/callgraph.py (see its SKILL.md)."""
import runpy
import sys
from pathlib import Path

script = Path(__file__).resolve().parent.parent / ".claude" / "skills" / "dev-dependency-map" / "scripts" / "callgraph.py"
sys.argv[0] = str(script)
runpy.run_path(str(script), run_name="__main__")
