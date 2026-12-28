"""Render the land pictures in headless Chrome from the site's own shader."""

import io
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAND = HERE / "land"


def project(id, form, mirror=False, gap=52):
    return {
        "width": 846,
        "height": 400,
        "form": form,
        "at": [0, 0],
        "flat": [[260, 90, 326, 230, 0.9]],
        "object": {
            "id": id,
            "mirror": mirror,
            "x": 233,
            "y": 72,
            "width": 380,
            "gap": gap,
        },
    }


# Sizes are in CSS px at the width of a GitHub profile README, 846. Files are twice that.
SCENES = {
    "banner": {
        "width": 846,
        "height": 420,
        "form": "contours",
        "at": [2300, 200],
        "flat": [[34, 214, 778, 140, 1]],
        "words": [{"text": "Nicholas Y.", "x": 29, "y": 196, "size": 181}],
    },
    "work-unasunder": project("unasunder", "blocks"),
    "work-omenos": project("omen", "rings", mirror=True),
    "work-0x354": project("0x354", "cells"),
    "work-pithica": project("pithica", "dunes", mirror=True, gap=20),
    "closing": {
        "width": 846,
        "height": 240,
        "form": "contours",
        "at": [5000, 700],
        "turn": [120, "blocks"],
        "flat": [[34, 74, 400, 90, 1]],
        "words": [{"text": "Let's talk", "x": 31, "y": 64, "size": 104}],
    },
}


def render_land(out, scenes=SCENES, quality=88):
    """Write one WebP per scene. Needs Google Chrome, playwright and Pillow."""
    from PIL import Image
    from playwright.sync_api import sync_playwright

    frag = (LAND / "surface.frag").read_text()
    shapes = (LAND / "forms.glsl").read_text()
    with sync_playwright() as p:
        # Local pictures are used as masks, which file pages may not do by default.
        browser = p.chromium.launch(
            channel="chrome", args=["--allow-file-access-from-files"]
        )
        page = browser.new_page(device_scale_factor=2)
        page.goto((LAND / "scene.html").as_uri())
        for name, scene in scenes.items():
            page.set_viewport_size({"width": scene["width"], "height": scene["height"]})
            page.evaluate("([s, f, g]) => draw(s, f, g)", [scene, frag, shapes])
            shot = Image.open(io.BytesIO(page.locator("#scene").screenshot()))
            shot.convert("RGB").save(out / f"{name}.webp", quality=quality, method=6)
        browser.close()


def render_icons(out, size=96):
    """The site's app icons, each on its own rounded tile."""
    from PIL import Image, ImageDraw

    for path in sorted((LAND / "icons").iterdir()):
        icon = Image.open(path).convert("RGBA")
        side = max(icon.size)
        if path.stem == "omenos":  # A bare light mark: leave room around it.
            side = round(side * 1.5)
        tile = Image.new("RGBA", (side, side), "#141414")
        tile.alpha_composite(icon, tuple((side - edge) // 2 for edge in icon.size))
        mask = Image.new("L", (size * 4, size * 4))
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, size * 4 - 1, size * 4 - 1), size * 0.8, fill=255
        )
        tile = tile.resize((size, size), Image.Resampling.LANCZOS)
        tile.putalpha(mask.resize((size, size), Image.Resampling.LANCZOS))
        tile.save(out / f"app-{path.stem}.webp", quality=88, method=6)
