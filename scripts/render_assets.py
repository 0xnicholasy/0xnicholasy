import argparse
import html
from functools import cache
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from github_stats import load_stats

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
FONTS = {
    "mono": TTFont(HERE / "fonts/jetbrains-mono-latin.woff2"),
}
# The metal business card of the site's Teardown design. Lime is only its edge.
METAL, BARE, SOFT, LIME = "#242524", "#F2F2F0", "#B9BAB8", "#A3E635"
# A day without activity is a dark hole; the busier the day, the more bright metal
# shows. Every active level keeps 3:1 contrast against the card.
MILLED = ("#121312", "#737472", "#9C9D9A", "#C8C9C6", "#F2F2F0")
WIDTH, HEIGHT, EDGE = 560, 254, 5


@cache
def face(font, weight):
    return FONTS[font].getGlyphSet(location={"wght": weight})


def fmt(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def label(text, x, y, size, font="mono", weight=400, tracking=0, color=SOFT):
    """Text as outlines, so it looks the same without the fonts. Raises when clipped."""
    glyphs, names = face(font, weight), FONTS[font].getBestCmap()
    scale = size / FONTS[font]["head"].unitsPerEm
    pen, bounds = SVGPathPen(glyphs, ntos=fmt), BoundsPen(glyphs)
    for char in text:
        glyph = glyphs[names[ord(char)]]
        for target in pen, bounds:
            glyph.draw(TransformPen(target, (scale, 0, 0, -scale, x, y)))
        x += glyph.width * scale + size * tracking
    left, top, right, bottom = bounds.bounds
    if left < 0 or top < 0 or right > WIDTH - 16 or bottom > HEIGHT:
        raise ValueError(f"Clipped text: {text}")
    return f'<path fill="{color}" d="{pen.getCommands()}"/>'


def squares(days, shift=0.0):
    return "".join(
        f"M{fmt(20 + i // 7 * 10 + shift)} {fmt(162 + i % 7 * 10 + shift)}h8v8h-8z"
        for i in days
    )


def activity_svg(stats, sample):
    period = "SAMPLE, past year" if sample else "Past year"
    parts = [
        f'<rect width="{WIDTH}" height="{HEIGHT}" rx="6" fill="{LIME}"/>',
        f'<rect width="{WIDTH}" height="{HEIGHT - EDGE}" rx="6" fill="{METAL}"/>',
        label(period, 20, 38, 20),
        label(f"Updated {stats['updated']}", WIDTH - 20 - 18 * 0.6 * 20, 38, 20),
    ]
    figures = [
        ("commits", "Commits"),
        ("opened", "PRs opened"),
        ("merged", "PRs merged"),
    ]
    for i, (key, name) in enumerate(figures):
        x, value = 20 + i * 182, f"{stats[key]:,}"
        size = min(54, 310 / len(value))
        parts.append(label(value, x - 2, 104, size, "mono", 700, -0.035, BARE))
        parts.append(label(name, x, 134, 20))
    # The lit lower lip of every hole, then one path per level.
    parts.append(f'<path fill="#50514F" d="{squares(range(364), 0.7)}"/>')
    for level, color in enumerate(MILLED):
        days = [i for i, value in enumerate(stats["levels"]) if value == level]
        if days:
            parts.append(f'<path fill="{color}" d="{squares(days)}"/>')
    title = (
        f"{period}: {stats['commits']:,} commits, {stats['opened']:,} PRs opened, "
        f"{stats['merged']:,} PRs merged, and one square a day for 52 weeks. "
        f"Updated {stats['updated']}."
    )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'width="{WIDTH}" height="{HEIGHT}" role="img">\n'
        f"<title>{html.escape(title)}</title>\n" + "\n".join(parts) + "\n</svg>\n"
    )
    if len(svg.encode()) >= 60000:
        raise ValueError("The activity card exceeds 60 KB")
    return svg


def main():
    parser = argparse.ArgumentParser(description="Regenerate the profile artwork")
    parser.add_argument(
        "--stats-only", action="store_true", help="Only draw the activity card"
    )
    parser.add_argument(
        "--fixture", type=Path, help="Read offline JSON and mark the card as a sample"
    )
    args = parser.parse_args()
    card = activity_svg(load_stats(args.fixture), args.fixture is not None)
    OUT.mkdir(exist_ok=True)
    (OUT / "github-year.svg").write_text(card)
    if not args.stats_only:
        # Imported here: the hourly workflow has no browser and does not need one.
        from render_land import render_icons, render_land

        render_land(OUT)
        render_icons(OUT)


if __name__ == "__main__":
    main()
