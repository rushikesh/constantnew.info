#!/usr/bin/env python3
"""Print due=true unless this is a scheduled run and the feeds were updated recently."""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

status = Path(__file__).resolve().parent.parent / "site/data/status.json"
due = True
if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and status.exists():
    updated = datetime.fromisoformat(json.loads(status.read_text())["updated"])
    due = datetime.now(timezone.utc) - updated >= timedelta(minutes=50)
print(f"due={str(due).lower()}")
