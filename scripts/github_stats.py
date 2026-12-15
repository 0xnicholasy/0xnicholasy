"""Read GitHub activity without exposing repository names or credentials."""

import json
import os
from datetime import UTC, date, datetime, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OVERVIEW = """
query Activity($from: DateTime!, $to: DateTime!, $opened: String!, $merged: String!) {
  user(login: "0xnicholasy") {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionLevel } }
      }
    }
  }
  opened: search(query: $opened, type: ISSUE, first: 1) { issueCount }
  merged: search(query: $merged, type: ISSUE, first: 1) { issueCount }
}
"""
# Commit search counts commits in every repository the token can read, including
# private organisation repositories. totalCommitContributions does not: it moves
# private-repo commits into restrictedContributionsCount, which also holds PRs and
# reviews, so it undercounts by an order of magnitude for org-heavy accounts.
COMMIT_SEARCH = "https://api.github.com/search/commits?"
# Every count and the heatmap cover the same 364 dates, ending today.
DAYS = 364
LEVELS = (
    "NONE",
    "FIRST_QUARTILE",
    "SECOND_QUARTILE",
    "THIRD_QUARTILE",
    "FOURTH_QUARTILE",
)


def call(url, body=None):
    token = os.getenv("GH_STATS_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not token:
        raise RuntimeError(
            "Set GH_STATS_TOKEN or GITHUB_TOKEN, or use --fixture for sample data"
        )
    request = Request(
        url,
        data=None if body is None else json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"GitHub HTTP {exc.code}: {exc.reason}") from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"GitHub connection failed: {exc}") from exc


def commit_count(since):
    query = f"author:0xnicholasy author-date:>={since.isoformat()}"
    url = COMMIT_SEARCH + urlencode({"q": query, "per_page": 1})
    return count(call(url)["total_count"])


def pr_queries(since):
    # Both use created: so merged stays a subset of opened. A merged: filter
    # would also count older PRs merged inside the window.
    opened = f"author:0xnicholasy type:pr created:>={since.isoformat()}"
    return {"opened": opened, "merged": opened + " is:merged"}


def graphql(query, start, end, extra=None):
    variables = {"from": start.isoformat(), "to": end.isoformat(), **(extra or {})}
    payload = call(
        "https://api.github.com/graphql", {"query": query, "variables": variables}
    )
    if payload.get("errors"):
        raise RuntimeError(
            "GitHub GraphQL: " + "; ".join(e["message"] for e in payload["errors"])
        )
    return payload["data"]


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError(f"Invalid contribution count: {value!r}")
    return value


def fetch_stats(now):
    # Request a full year and take exactly 364 consecutive dates, including today.
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    since = now.date() - timedelta(days=DAYS - 1)
    data = graphql(OVERVIEW, midnight - timedelta(days=364), now, pr_queries(since))
    user = data["user"]
    if not user:
        raise ValueError("GitHub returned no user for 0xnicholasy")
    calendar = user["contributionsCollection"]["contributionCalendar"]
    by_date = {
        date.fromisoformat(day["date"]): LEVELS.index(day["contributionLevel"])
        for week in calendar["weeks"]
        for day in week["contributionDays"]
    }
    levels = [by_date[now.date() - timedelta(days=i)] for i in reversed(range(DAYS))]
    return {
        "updated": now.date().isoformat(),
        "commits": commit_count(since),
        "opened": data["opened"]["issueCount"],
        "merged": data["merged"]["issueCount"],
        "levels": levels,
    }


def load_stats(fixture):
    try:
        stats = (
            json.loads(fixture.read_text())
            if fixture
            else fetch_stats(datetime.now(UTC))
        )
        stats["updated"] = date.fromisoformat(stats["updated"]).isoformat()
        for key in ("commits", "opened", "merged"):
            count(stats[key])
        if stats["merged"] > stats["opened"]:
            raise ValueError("Merged PR count exceeds opened PR count")
        if len(stats["levels"]) != DAYS or any(count(n) > 4 for n in stats["levels"]):
            raise ValueError("Expected 364 contribution levels between 0 and 4")
        return stats
    except (
        OSError,
        RuntimeError,
        KeyError,
        TypeError,
        ValueError,
        AttributeError,
    ) as exc:
        source = fixture or "GitHub GraphQL"
        raise SystemExit(
            f"Could not load stats from {source}: {exc}. No SVGs written."
        ) from exc
