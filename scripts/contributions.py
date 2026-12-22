"""Save this year's calendar and the profile stats to contributions.json, using the gh CLI."""
import datetime
import json
import subprocess
from pathlib import Path

today = datetime.datetime.now(datetime.timezone.utc).date()
query = (f'{{user(login:"devnixbyte"){{followers{{totalCount}} pullRequests{{totalCount}} '
         'repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false)'
         '{totalCount nodes{languages(first:20){edges{size node{name}}}}} '
         f'contributionsCollection(from:"{today.year}-01-01T00:00:00Z",'
         f'to:"{today.year}-12-31T23:59:59Z"){{totalCommitContributions contributionCalendar{{totalContributions '
         'weeks{contributionDays{contributionCount date weekday}}}}}}')
reply = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"],
                       check=True, capture_output=True, text=True).stdout
user = json.loads(reply)["data"]["user"]
calendar = user["contributionsCollection"]["contributionCalendar"]
languages = {}
for repo in user["repositories"]["nodes"]:
    for edge in repo["languages"]["edges"]:
        name = edge["node"]["name"]
        languages[name] = languages.get(name, 0) + edge["size"]
data = {"today": today.isoformat(), "total": calendar["totalContributions"],
        "weeks": [[[d["date"], d["weekday"], d["contributionCount"]] for d in week["contributionDays"]]
                  for week in calendar["weeks"]],
        "commits": user["contributionsCollection"]["totalCommitContributions"],
        "repos": user["repositories"]["totalCount"],
        "pulls": user["pullRequests"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "languages": sorted(languages.items(), key=lambda item: -item[1])}
(Path(__file__).resolve().parent.parent / "contributions.json").write_text(
    json.dumps(data, separators=(",", ":")) + "\n")
