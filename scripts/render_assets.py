import argparse
import html
import math
from functools import cache
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from github_stats import load_stats

HERE = Path(__file__).resolve().parent
out = HERE.parent / "assets"
fonts = [
    TTFont(HERE / "fonts" / f"geist{suffix}-latin.woff2") for suffix in ["", "-mono"]
]


@cache
def face(m, w):
    return fonts[m].getGlyphSet(location={"wght": w})


def fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


heads = {
    "proof": "Proof",
    "work": "Selected Work",
    "apps": "Apps & Open Source",
    "process": "How I Work",
    "stack": "Tech Stack",
    "off": "Off the Keyboard",
    "connect": "Connect",
}
stack = [
    ["Claude Code", "MCP", "OpenAI API"],
    ["LangChain", "n8n"],
    ["Solidity", "Foundry", "Hardhat"],
    ["Ethers.js", "OpenZeppelin"],
    ["Chainlink", "Solana", "Anchor"],
    ["TypeScript", "React", "Next.js"],
    ["Tailwind CSS"],
    ["FastAPI", "Python", "Rust"],
    ["PostgreSQL", "MongoDB", "MySQL"],
    ["AWS", "Docker", "Vercel"],
    ["ERC Standards", "Contract Security"],
    ["DeFi / Restaking", "Move (Aptos)"],
    ["NestJS", "Node.js", "Java"],
]
contacts = {
    "website": "0xnicholasy.xyz",
    "linkedin": "LinkedIn",
    "x": "X",
    "medium": "Medium",
    "telegram": "Telegram",
    "email": "Email",
    "github": "GitHub",
    "threads": "Threads",
}
THEMES = [
    (
        "dark",
        "#EDEDEE",
        "#A3E635",
        "#131315",
        "#1A1A1D",
        "#3A3A40",
        "#99999E",
        "#0B0B0C",
    ),
    (
        "light",
        "#111112",
        "#6D28D9",
        "#FFFFFF",
        "#F6F6F7",
        "#C9C9CE",
        "#69696D",
        "#FFFFFF",
    ),
]


class Canvas:
    def __init__(self, theme, ink, accent, surface, raised, border, muted, bg):
        self.theme, self.ink, self.accent = theme, ink, accent
        self.surface, self.raised, self.border, self.muted, self.bg = (
            surface,
            raised,
            border,
            muted,
            bg,
        )
        self.parts = []
        self.bounds = []

    def label(
        self,
        s,
        x,
        y,
        size,
        weight=500,
        mono=False,
        tracking=-0.04,
        color=None,
        outline=False,
    ):
        font = fonts[mono]
        gs = face(mono, weight)
        k = size / font["head"].unitsPerEm
        pen = SVGPathPen(gs, ntos=fmt)
        b = BoundsPen(gs)
        for c in s:
            g = gs[font.getBestCmap()[ord(c)]]
            for p in pen, b:
                g.draw(TransformPen(p, (k, 0, 0, -k, x, y)))
            x += g.width * k + size * tracking
        self.bounds.append(b.bounds)
        prop = (
            f'fill="none" stroke="{self.accent}" stroke-width="1.6"'
            if outline
            else f'fill="{color or self.ink}"'
        )
        self.parts.append(f'<path {prop} d="{pen.getCommands()}"/>')
        return x - size * tracking

    def rect(self, x, y, w, h, fill, stroke=None, r=0):
        edge = f' stroke="{stroke}"' if stroke else ""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"{edge}/>'
        )

    def save(self, name, title, w, h, display_size=None):
        w = math.ceil(w)
        for left, t, r, b in self.bounds:
            if not (left >= 0 and t >= 0 and r < w and b < h):
                raise ValueError(f"Clipped glyph in {title}")
        width, height = display_size or (w, h)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {w} {h}">\n<title>{html.escape(title)}</title>\n<!-- Geist and Geist Mono outlines -->\n'
            + "\n".join(self.parts)
            + "\n</svg>\n"
        )
        if len(svg.encode()) >= 60000:
            raise ValueError(f"{name} exceeds 60 KB")
        (out / f"{name}-{self.theme}.svg").write_text(svg)
        self.parts.clear()
        self.bounds.clear()


def render_static(c):
    c.rect(4, 14, 8, 8, c.accent)
    c.label("//", 23, 25, 19, 500, True, 0.04, c.accent)
    c.label("HEY, I'M", 58, 25, 19, 500, True, 0.08, c.muted)
    end = c.label("Nicholas", -2, 112, 92, 510, False, -0.06)
    c.label("Y.", end + 16, 112, 92, 710, False, -0.055, outline=True)
    # Orthographic point sphere with the same accent as the name outline.
    for j in range(3):
        d = ""
        for i in range(730):
            z = 1 - 2 * (i + 0.5) / 730
            a = i * math.pi * (3 - math.sqrt(5))
            x = math.cos(a) * math.sqrt(1 - z * z)
            y = math.sin(a) * math.sqrt(1 - z * z)
            if (2 if i % 29 == 0 else 1 if z > 0 else 0) != j:
                continue
            d += f"M{682 + x * 66:.1f} {70 + y * 66:.1f}h.01"
        c.parts.append(
            f'<path fill="none" stroke="{c.accent if j == 2 else c.ink}" opacity="{[0.12, 0.44, 1][j]}" stroke-linecap="round" stroke-width="{[1.5, 2.2, 3.8][j]}" d="{d}"/>'
        )
    c.save("intro", "Hey, I'm Nicholas Y.", 768, 140)
    for name, s in heads.items():
        heading(c, name, s)
    for i, (name, value) in enumerate(
        [("omen", "Solo"), ("lexer", "$510k"), ("animoca", "700+"), ("academy", "5")]
    ):
        c.rect(0.5, 0.5, 351, 79, c.raised, c.border, 8)
        c.label(value, 17, 56, 46, 510, False, -0.055)
        # A shared isometric block motif from the banner.
        for n in range(4):
            x = 246 + n * 23
            c.parts.append(
                f'<path fill="none" stroke="{c.accent if i == n else c.border}" stroke-linejoin="round" d="M{x} 35l10 -5 10 5v11l-10 5 -10 -5z m0 0 10 5 10 -5m-10 5v11"/>'
            )
        c.save("stat-" + name, value, 352, 80, display_size=(440, 100))
    for i, group in enumerate(stack):
        x = 0
        for s in group:
            w = math.ceil(len(s) * (0.6 + 0.012) * 12 + 24)
            c.rect(x + 0.5, 0.5, w - 1, 29, c.surface, c.border, 5)
            end = c.label(s, x + 12, 19, 12, 500, True, 0.012)
            assert end < x + w - 7
            x += w + 6
        c.save("tech-" + str(i + 1), ", ".join(group), x - 6, 34)
    for name, s in contacts.items():
        primary = name == "website"
        w = math.ceil(13 * 0.6 * len(s)) + 46
        c.rect(
            0.5,
            0.5,
            w - 1,
            35,
            c.accent if primary else c.surface,
            c.accent if primary else c.border,
            6,
        )
        c.label(s, 12, 22, 13, 530, True, 0, c.bg if primary else c.ink)
        c.parts.append(
            f'<path stroke="{c.bg if primary else c.accent}" stroke-width="1.5" fill="none" d="M{w - 21} 22l8 -8m-8 0h8v8"/>'
        )
        c.save("contact-" + name, s, w, 36)


def heading(c, name, s):
    c.label("//", 1, 34, 21, 500, True, -0.08, c.accent)
    end = c.label(s, 35, 35, 29, 530, False, -0.043)
    c.rect(math.ceil(end + 11), 28, 6, 6, c.accent)
    c.save(name, s, end + 21, 44)


def ramp(base, accent):
    """Match the site's five sRGB accentRamp stops."""
    start, end = bytes.fromhex(base[1:]), bytes.fromhex(accent[1:])
    return [
        "#"
        + bytes(int(a + (b - a) * weight + 0.5) for a, b in zip(start, end))
        .hex()
        .upper()
        for weight in (0, 0.3, 0.5, 0.75, 1)
    ]


def render_activity(c, stats, sample):
    heading(c, "github-activity", "GitHub Activity")
    c.rect(0.5, 0.5, 767, 307, c.surface, c.border, 10)
    c.rect(21, 23, 8, 8, c.accent)
    period = "SAMPLE / PAST YEAR" if sample else "PAST YEAR"
    updated = "updated " + stats["updated"]
    c.label(period, 41, 33, 20, 550, True, 0.04, c.accent)
    c.label(updated, 544, 33, 18, 500, True, 0.02, c.muted)
    metrics = [
        ("commits", "COMMITS"),
        ("opened", "PRS OPENED"),
        ("merged", "PRS MERGED"),
    ]
    for i, (key, title) in enumerate(metrics):
        x = 21 + i * 246
        c.rect(x + 0.5, 51.5, 233, 98, c.raised, c.border, 7)
        value = f"{stats[key]:,}"
        size = min(44, 310 / len(value))
        c.label(value, x + 15, 101, size, 530, False, -0.045)
        c.label(title, x + 16, 132, 20, 500, True, 0.04, c.muted)

    c.label("LAST 52 WEEKS", 21, 181, 18, 500, True, 0.04, c.muted)
    colors = ramp("#242428" if c.theme == "dark" else "#E2E2E5", c.accent)
    # One path per intensity keeps all 364 squares compact.
    for level, color in enumerate(colors):
        cells = "".join(
            f"M{21 + (i // 7) * 14} {194 + (i % 7) * 14}h10v10h-10z"
            for i, value in enumerate(stats["levels"])
            if value == level
        )
        if cells:
            c.parts.append(f'<path fill="{color}" d="{cells}"/>')
    title = f"{period}: {stats['commits']:,} commits, {stats['opened']:,} PRs opened, {stats['merged']:,} PRs merged. Contributions over the last 52 weeks, {updated}."
    c.save("github-stats", title, 768, 308)


def main():
    parser = argparse.ArgumentParser(description="Regenerate the profile SVGs")
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="Only generate the GitHub Activity section",
    )
    parser.add_argument(
        "--fixture",
        type=Path,
        help="Read offline JSON and mark the panel as sample data",
    )
    args = parser.parse_args()
    stats = load_stats(args.fixture)
    out.mkdir(exist_ok=True)
    for theme in THEMES:
        canvas = Canvas(*theme)
        render_activity(canvas, stats, args.fixture is not None)
        if not args.stats_only:
            render_static(canvas)


if __name__ == "__main__":
    main()
