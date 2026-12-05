"""process_logo turns a provided logo into the deck assets; check it on a synthetic lockup."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import process_logo  # noqa: E402

GREEN = (0x35, 0xCA, 0x66)
NAVY = (0x12, 0x1E, 0x3C)


def make_lockup(path):
    """A 'wordmark' block on the left and a square 'symbol' on the right, on white paper (an opaque export)."""
    im = Image.new("RGBA", (400, 120), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([20, 40, 220, 80], fill=NAVY + (255,))
    d.rectangle([300, 20, 380, 100], fill=GREEN + (255,))
    im.save(path)


def test_process_writes_assets_and_isolates_the_mark(tmp_path):
    src = tmp_path / "logo.png"
    make_lockup(src)
    out = tmp_path / "assets"
    meta = process_logo.process(str(src), str(out))

    for name in [
        "logo-navy.png",
        "logo-white.png",
        "mark-navy.png",
        "mark-white.png",
        "app-badge.png",
        "palette.json",
    ]:
        assert (out / name).is_file(), name
    assert json.loads((out / "palette.json").read_text())["files"] == meta["files"]

    logo = Image.open(out / "logo-navy.png")
    assert logo.size == (361, 81)  # trimmed to the ink bounding box

    mark = Image.open(out / "mark-navy.png").convert("RGBA")
    assert mark.width == mark.height  # padded square
    colors = {c for _, c in mark.getcolors(1 << 16) if c[3] == 255}
    assert colors == {GREEN + (255,)}  # only the symbol, not the wordmark

    white = Image.open(out / "logo-white.png").convert("RGBA")
    assert {c[:3] for _, c in white.getcolors(1 << 16) if c[3] > 0} == {(255, 255, 255)}

    # most saturated swatch = the green symbol (the palette sampler quantizes colours slightly)
    primary = tuple(int(meta["primary"][i : i + 2], 16) for i in (1, 3, 5))
    assert all(abs(a - b) <= 12 for a, b in zip(primary, (0x35, 0xCA, 0x66))), meta[
        "primary"
    ]
    assert meta["roles"][0] == "primary"


def test_hex_helpers_and_palette_completion():
    assert process_logo.parse_hex("#35CA66") == GREEN
    assert process_logo.parse_hex("fff") == (255, 255, 255)
    assert process_logo.pick_primary(["#121E3C", "#35CA66", "#EEEEEE"]) == GREEN
    hexes, roles = process_logo.derive_support(["#35CA66"])
    assert hexes[0] == "#35CA66"
    assert roles[:1] == ["primary"] and {"ink", "surface", "background"} <= set(roles)
    assert len(hexes) == len(roles) <= 6
