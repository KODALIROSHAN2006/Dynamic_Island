"""Generate this project's icon and status artwork. Requires FFmpeg with librsvg and Pillow."""

from __future__ import annotations

import math
import subprocess
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "assets"
DEFS = """
<linearGradient id="body" x2=".8" y2="1"><stop stop-color="#f4ffff"/>
<stop offset=".54" stop-color="#a1d9d8"/><stop offset="1" stop-color="#507f88"/></linearGradient>
<linearGradient id="cloud" x2=".12" y2="1"><stop stop-color="#edfaff"/>
<stop offset="1" stop-color="#799bab"/></linearGradient>
<linearGradient id="sun" x2=".85" y2="1"><stop stop-color="#fff29c"/>
<stop offset="1" stop-color="#fa9e51"/></linearGradient>
<linearGradient id="brand" x2="1" y2="1"><stop stop-color="#284357"/>
<stop offset="1" stop-color="#10252e"/></linearGradient>
"""


def sun(x: int, y: int, scale: float = 1) -> str:
    rays = "".join(
        f'<path d="M{32+14*math.cos(a):.2f} {32+14*math.sin(a):.2f}'
        f' L{32+19*math.cos(a):.2f} {32+19*math.sin(a):.2f}"/>'
        for a in (i * math.pi / 4 for i in range(8))
    )
    return (
        f'<g transform="translate({x} {y}) scale({scale}) translate(-32 -32)">'
        f'<g stroke="#ffcb70" stroke-width="2.6" stroke-linecap="round">{rays}</g>'
        '<circle cx="32" cy="32" r="11" fill="url(#sun)" stroke="#fff2ac"/></g>'
    )


def moon(x: int, y: int, scale: float = 1) -> str:
    return (
        f'<g transform="translate({x} {y}) scale({scale}) translate(-32 -32)">'
        '<path d="M36 15a16 16 0 1 0 13 21c-12 5-23-6-13-21Z"'
        ' fill="#c9e9fc" stroke="#93b8d2" stroke-width="1.1"/>'
        '<path d="M47 15v8m-4-4h8" stroke="#e5faff" stroke-linecap="round"/></g>'
    )


def cloud(y: int) -> str:
    return (
        f'<path transform="translate(0 {y})"'
        ' d="M16 42a9 9 0 1 1 2-18 13 13 0 0 1 24-3 11 11 0 0 1 1 21Z"'
        ' fill="url(#cloud)" stroke="#8aaeBD" stroke-width="1.1"/>'
    )


def weather() -> dict[str, str]:
    rain = '<path d="m21 44-4 7m13-7-4 7m13-7-4 7" fill="none" stroke="#73dced" stroke-linecap="round" stroke-width="2.4"/>'
    lightning = '<path d="m33 38-10 13h8l-2 10 12-16h-8l5-7Z" fill="#ffd367" stroke="#a8782e"/>'
    fog = '<path d="M15 44h32m-27 5h28m-31 5h21" fill="none" stroke="#a7ced1" stroke-linecap="round" stroke-width="2.4"/>'
    snow = "".join(
        f'<path d="M{x-3} 49h6m-3-3v6m-2-5 4 4m-4 0 4-4" stroke="#d9f5ff" stroke-linecap="round"/>'
        for x in (21, 32, 43)
    )
    return {
        "sun": sun(32, 32),
        "moon": moon(32, 32),
        "cloud": cloud(3),
        "cloud-sun": sun(42, 23, .88) + cloud(6),
        "cloud-moon": moon(41, 24, .86) + cloud(6),
        "cloud-rain": cloud(-2) + rain,
        "cloud-lightning": cloud(-2) + lightning,
        "cloud-snow": cloud(-2) + snow,
        "cloud-fog": cloud(-3) + fog,
    }


def devices() -> dict[str, str]:
    bud = (
        '<path d="M15 17Q19 13 25 16l5 4v9l-5 5-2 9q-1 4-6 3-4-1-4-5l1-9'
        'q-6-4-5-9 1-4 6-6Z" fill="url(#body)" stroke="#42626d" stroke-width="1"/>'
        '<path d="m24 20 5 2v5l-5 3-3-3v-4Z" fill="#234855"/>'
        '<path d="M17 36v5" stroke="#e5fffd" stroke-linecap="round"/>'
    )
    return {
        "earbuds": bud + '<g transform="translate(64 0) scale(-1 1)">' + bud + "</g>",
        "headphones": (
            '<path d="M12 36v-7a20 20 0 0 1 40 0v7" fill="none" stroke="#37606f" stroke-width="7"/>'
            '<path d="M12 34v-7a20 20 0 0 1 40 0v7" fill="none" stroke="url(#body)" stroke-width="4"/>'
            '<rect x="8" y="31" width="14" height="20" rx="5" fill="url(#body)" stroke="#42626d"/>'
            '<rect x="42" y="31" width="14" height="20" rx="5" fill="url(#body)" stroke="#42626d"/>'
            '<path d="M18 35v12m28-12v12" stroke="#234855" stroke-linecap="round" stroke-width="3"/>'
        ),
        "speaker": (
            '<rect x="11" y="16" width="42" height="32" rx="10" fill="url(#body)" stroke="#42626d"/>'
            '<rect x="15" y="21" width="34" height="22" rx="8" fill="#203b49"/>'
            '<circle cx="25" cy="32" r="5" fill="#789ba2"/><circle cx="39" cy="32" r="5" fill="#789ba2"/>'
            '<path d="M29 18h6" stroke="#d5fff8" stroke-linecap="round"/>'
        ),
    }


MARK = (
    '<rect x="4" y="4" width="56" height="56" rx="15" fill="url(#brand)"/>'
    '<path d="M12 41c10-17 24-24 40-20M13 47c14-3 25-9 34-20"'
    ' fill="none" stroke="#6be5c2" stroke-linecap="round" stroke-width="3.6"/>'
    '<circle cx="48" cy="19" r="5" fill="#e2fff3"/>'
    '<circle cx="18" cy="40" r="3.5" fill="#8cb8fa"/>'
)


def raster(art: str, edge: int) -> bytes:
    markup = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{edge}" height="{edge}" viewBox="0 0 64 64">'
        f"<defs>{DEFS}</defs>{art}</svg>"
    )
    with TemporaryDirectory() as directory:
        svg = Path(directory) / "asset.svg"
        svg.write_text(markup, encoding="utf-8")
        result = subprocess.run(
            [
                "ffmpeg", "-loglevel", "error", "-c:v", "librsvg", "-i", str(svg),
                "-frames:v", "1", "-threads", "1", "-f", "image2pipe",
                "-c:v", "png", "pipe:1",
            ],
            capture_output=True,
            check=False,
        )
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors="replace"))
        return result.stdout


def main() -> None:
    for name, art in weather().items():
        (ROOT / f"orbit-weather-{name}.png").write_bytes(raster(art, 64))
    for name, art in devices().items():
        (ROOT / f"orbit-device-{name}.png").write_bytes(raster(art, 96))
    with Image.open(BytesIO(raster(MARK, 256))) as icon:
        icon.save(
            ROOT / "island.ico", sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)]
        )


if __name__ == "__main__":
    main()
