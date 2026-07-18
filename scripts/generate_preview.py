"""Generate docs/preview.gif — an animated tour of the webapp.

Maintainer tool, not part of the app. Requires a running instance (demo mode
recommended) plus: pip install playwright pillow && playwright install chromium

Run: python -m scripts.generate_preview [base_url]
"""

import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
OUT_DIR = Path("docs")
FRAME_DIR = OUT_DIR / "_frames"
GIF_PATH = OUT_DIR / "preview.gif"
VIEWPORT = {"width": 1280, "height": 800}
GIF_WIDTH = 1000

# (name, path, [(delay_ms_before_shot, frame_display_ms)], setup)
SHOTS = [
    ("landing", "/", [(350, 900), (600, 700), (700, 700), (900, 2200)], None),
    ("dashboard", "/dashboard", [(1800, 2600)], None),
    ("anomalies", "/anomalies", [(1200, 2200)], None),
    ("chat", "/chat-ui", [(900, 1300)], "chat"),
    ("chat_answer", None, [(1500, 2600)], None),  # after the question is asked
    ("digest", "/digest-ui", [(1600, 2400)], None),
    ("providers", "/providers", [(1200, 2200)], None),
]


def capture() -> list[tuple[Path, int]]:
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    frames: list[tuple[Path, int]] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport=VIEWPORT, color_scheme="light")
        index = 0
        for name, path, timings, setup in SHOTS:
            if path is not None:
                page.goto(f"{BASE_URL}{path}")
            if setup == "chat":
                page.wait_for_timeout(600)
                page.fill("#chat-input", "Why did my bill spike?")
            for delay_ms, display_ms in timings:
                page.wait_for_timeout(delay_ms)
                frame_path = FRAME_DIR / f"{index:02d}_{name}.png"
                page.screenshot(path=str(frame_path))
                frames.append((frame_path, display_ms))
                index += 1
            if setup == "chat":
                page.click("#chat-form button")
        browser.close()
    return frames


def assemble(frames: list[tuple[Path, int]]) -> None:
    images = []
    durations = []
    for frame_path, display_ms in frames:
        img = Image.open(frame_path).convert("RGB")
        ratio = GIF_WIDTH / img.width
        img = img.resize((GIF_WIDTH, int(img.height * ratio)), Image.LANCZOS)
        images.append(img.convert("P", palette=Image.ADAPTIVE, colors=192))
        durations.append(display_ms)
    images[0].save(
        GIF_PATH,
        save_all=True,
        append_images=images[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    size_mb = GIF_PATH.stat().st_size / 1_048_576
    print(f"Wrote {GIF_PATH} ({len(images)} frames, {size_mb:.1f} MB)")


if __name__ == "__main__":
    assemble(capture())
