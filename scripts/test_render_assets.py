"""Offline checks for the activity card and the pictures the README shows."""

import re
import unittest
from pathlib import Path

from github_stats import load_stats
from render_assets import OUT, activity_svg, label

HERE = Path(__file__).parent


class ArtworkTests(unittest.TestCase):
    def test_sample_card_is_marked_and_shows_every_day(self):
        stats = load_stats(HERE / "fixtures/sample-stats.json")
        sample, live = activity_svg(stats, True), activity_svg(stats, False)
        self.assertIn("<title>SAMPLE", sample)
        self.assertIn(label("SAMPLE, past year", 20, 38, 20), sample)
        self.assertNotIn("SAMPLE", live)
        self.assertNotIn("SAMPLE", (OUT / "github-year.svg").read_text())
        # Every day is drawn twice: its lit lip and its square.
        self.assertEqual(live.count("h8v8h-8z"), 2 * 364)

    def test_readme_pictures_exist(self):
        readme = (HERE.parent / "README.md").read_text()
        for name in re.findall(r'src="\./assets/([^"]+)"', readme):
            self.assertTrue((OUT / name).is_file(), name)
