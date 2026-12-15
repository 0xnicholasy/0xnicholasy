# Profile SVGs

From the repository root, use Python 3.12 and install the pinned dependencies once.

```sh
python3 -m pip install -r scripts/requirements.txt
```

Regenerate every SVG offline with the example data. This replaces live stats with a panel marked SAMPLE.

```sh
python3 -B scripts/render_assets.py --fixture scripts/fixtures/sample-stats.json
```

For a live rebuild, export `GH_STATS_TOKEN` or `GITHUB_TOKEN` in your shell and run `python3 -B scripts/render_assets.py`. Add `--stats-only` to refresh just the activity heading and panel. The workflow does this every hour at minute 17, on manual dispatch and on pushes to `main` touching `scripts/`. GitHub can delay scheduled runs during busy periods, so a refresh may land later than the hour. A run commits only when a number or heatmap square changes.

Without a `GH_STATS_TOKEN` repository secret, the workflow uses `GITHUB_TOKEN` and counts public activity only, so the numbers drop sharply for work done in private organisation repositories.
To count private and organisation work, store a personal access token as the `GH_STATS_TOKEN` repository secret. A [fine-grained token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) covers one resource owner only, so it sees either your own repositories or one organisation, not both. To cover several owners, use a classic token with the `repo` scope; note that scope also grants write access. The workflow publishes only aggregate counts and activity levels, never repository names.

Every number covers the same 364 dates as the heatmap, ending today. Commits use GitHub commit search (`author:0xnicholasy author-date:>=<start>`), which counts commits on default branches of every repository the token can read. The GraphQL `totalCommitContributions` field is not used: it moves private-repo commits into `restrictedContributionsCount`, which also holds PRs and reviews, and undercounted by more than 10x here. PR searches count authored PRs created since the start date and the merged subset of those. A PR opened before the window and merged inside it is not counted, so merged never exceeds opened. The heatmap uses GitHub's daily contribution levels for the last 364 dates, grouped into 52 weeks ending today.

Edit the badge groups and labels in `render_assets.py` and keep the matching README alt text in sync. The two variable Latin WOFF2 subsets from Next.js are outlined at build time. See the [Geist license](fonts/OFL.txt) from [vercel/geist-font](https://github.com/vercel/geist-font/blob/main/OFL.txt).

Run the offline tests with `python3 -B -m unittest discover -s scripts`.
