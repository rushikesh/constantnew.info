#!/usr/bin/env python3
"""Fail the run, so GitHub emails the owner, if most feeds could not be updated."""
import json
import sys
from pathlib import Path

s = json.loads((Path(__file__).resolve().parent.parent / "site/data/status.json").read_text())
print(f"{s['ok']} of {s['total']} feeds updated")
sys.exit(s["ok"] < s["total"] / 2)
