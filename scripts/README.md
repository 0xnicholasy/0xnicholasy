# Profile artwork

From the repository root, use Python 3.12 and install the pinned dependencies once. The second file is only for the pictures, which also need Google Chrome.

```sh
python3 -m pip install -r scripts/requirements.txt -r scripts/requirements-land.txt
```

Regenerate everything offline with the example data. This replaces the live activity card with one marked SAMPLE, so don't commit that card.

```sh
python3 -B scripts/render_assets.py --fixture scripts/fixtures/sample-stats.json
```

For a live rebuild, export `GH_STATS_TOKEN` or `GITHUB_TOKEN` in your shell and run `python3 -B scripts/render_assets.py`. Add `--stats-only` to refresh just the activity card, `assets/github-year.svg`, which needs no browser. The workflow does this every hour at minute 17, on manual dispatch and on pushes to `main` touching `scripts/`. GitHub can delay scheduled runs during busy periods, so a refresh may land later than the hour. A run commits only when the card changes.

## Pictures

`render_land.py` lists every picture and its settings. `land/scene.html` draws them with `land/surface.frag`, the shader behind the opening of [0xnicholasy.xyz](https://www.0xnicholasy.xyz/en?design=teardown), and `land/forms.glsl`, the four other forms the land takes further down that site. The project pictures and app icons in `land/` are the site's own files. When the site changes one of these, copy it here and render again.

## Numbers

Without a `GH_STATS_TOKEN` repository secret, the workflow uses `GITHUB_TOKEN` and counts public activity only, so the numbers drop sharply for work done in private organisation repositories.
To count private and organisation work, store a personal access token as the `GH_STATS_TOKEN` repository secret. A [fine-grained token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) covers one resource owner only, so it sees either your own repositories or one organisation, not both. To cover several owners, use a classic token with the `repo` scope. That scope also grants write access. The workflow publishes only aggregate counts and activity levels, never repository names.

Every number covers the same 364 dates as the squares, ending today. Commits use GitHub commit search (`author:0xnicholasy author-date:>=<start>`), which counts commits on default branches of every repository the token can read. The GraphQL `totalCommitContributions` field is not used: it moves private-repo commits into `restrictedContributionsCount`, which also holds PRs and reviews, and undercounted by more than 10x here. PR searches count authored PRs created since the start date and the merged subset of those. A PR opened before the window and merged inside it is not counted, so merged never exceeds opened. The squares use GitHub's daily contribution levels for the last 364 dates, grouped into 52 weeks ending today.

## Fonts and tests

The two variable Latin WOFF2 subsets are [Familjen Grotesk](https://github.com/Familjen-Sthlm/Familjen-Grotesk) ([licence](fonts/OFL-FamiljenGrotesk.txt)) and [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) ([licence](fonts/OFL-JetBrainsMono.txt)). The activity card holds outlines, so it needs no font when it is shown.

Run the offline tests with `python3 -B -m unittest discover -s scripts`.
