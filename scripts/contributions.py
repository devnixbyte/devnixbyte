"""Save this year's contribution calendar to contributions.json, using the gh CLI."""
import datetime
import json
import subprocess
from pathlib import Path

today = datetime.datetime.now(datetime.timezone.utc).date()
query = (f'{{user(login:"devnixbyte"){{contributionsCollection(from:"{today.year}-01-01T00:00:00Z",'
         f'to:"{today.year}-12-31T23:59:59Z"){{contributionCalendar{{totalContributions '
         'weeks{contributionDays{contributionCount date weekday}}}}}}')
reply = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"],
                       check=True, capture_output=True, text=True).stdout
calendar = json.loads(reply)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
data = {"today": today.isoformat(), "total": calendar["totalContributions"],
        "weeks": [[[d["date"], d["weekday"], d["contributionCount"]] for d in week["contributionDays"]]
                  for week in calendar["weeks"]]}
(Path(__file__).resolve().parent.parent / "contributions.json").write_text(
    json.dumps(data, separators=(",", ":")) + "\n")
