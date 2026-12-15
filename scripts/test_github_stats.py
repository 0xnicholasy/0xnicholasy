"""Offline checks for date boundaries, auth, and partial GraphQL responses."""

import io
import os
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import github_stats as stats


class ActivityTests(unittest.TestCase):
    @patch("github_stats.call")
    @patch("github_stats.graphql")
    def test_commit_search_and_rolling_calendar(self, query, rest):
        now = datetime(2025, 1, 1, 3, tzinfo=UTC)
        days = [
            {
                "date": (now.date() - timedelta(days=i)).isoformat(),
                "contributionLevel": stats.LEVELS[i % 5],
            }
            for i in range(365)
        ]
        calendar = {"weeks": [{"contributionDays": days}]}
        overview = {
            "user": {
                "contributionsCollection": {"contributionCalendar": calendar},
            },
            "opened": {"issueCount": 60},
            "merged": {"issueCount": 49},
        }
        query.return_value = overview
        # Commit search, not totalCommitContributions: the latter drops
        # private org commits into restrictedContributionsCount.
        rest.return_value = {"total_count": 6745}
        result = stats.fetch_stats(now)
        self.assertEqual(result["commits"], 6745)
        # Every count uses the heatmap's first date, 2024-01-04 for this `now`.
        url = rest.call_args.args[0]
        self.assertTrue(url.startswith(stats.COMMIT_SEARCH))
        self.assertEqual(
            parse_qs(urlsplit(url).query)["q"],
            ["author:0xnicholasy author-date:>=2024-01-04"],
        )
        prs = query.call_args.args[3]
        self.assertEqual(
            prs["opened"], "author:0xnicholasy type:pr created:>=2024-01-04"
        )
        # Merged must filter on created: too, so it never exceeds opened.
        self.assertEqual(prs["merged"], prs["opened"] + " is:merged")
        self.assertEqual((result["opened"], result["merged"]), (60, 49))
        self.assertEqual(result["levels"], [i % 5 for i in reversed(range(364))])
        self.assertEqual(query.call_count, 1)

    @patch("github_stats.urlopen")
    def test_partial_results_fail_with_either_token(self, request):
        for env, expected in [
            ({"GITHUB_TOKEN": "default"}, "default"),
            ({"GITHUB_TOKEN": "default", "GH_STATS_TOKEN": "custom"}, "custom"),
        ]:
            with self.subTest(expected), patch.dict(os.environ, env, clear=True):
                request.return_value = io.BytesIO(
                    b'{"data":{},"errors":[{"message":"Denied"}]}'
                )
                with self.assertRaisesRegex(SystemExit, "Denied"):
                    stats.load_stats(None)
                self.assertEqual(
                    request.call_args.args[0].get_header("Authorization"),
                    f"Bearer {expected}",
                )

    @patch("github_stats.fetch_stats")
    def test_invalid_data_is_rejected(self, fetch):
        valid = stats.load_stats(Path(__file__).parent / "fixtures/sample-stats.json")
        for invalid in (
            {"levels": [0] * 363},
            {"commits": None},
            {"merged": valid["opened"] + 1},
        ):
            fetch.return_value = valid | invalid
            with self.assertRaisesRegex(SystemExit, "No SVGs written"):
                stats.load_stats(None)
