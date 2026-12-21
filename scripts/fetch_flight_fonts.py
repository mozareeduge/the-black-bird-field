"""Fetch, pin and subset the Flight web fonts (all SIL OFL 1.1) into public/fonts/flight/.

Run from the repository root with a Python that has fonttools + brotli:

    python scripts/fetch_flight_fonts.py

Source: the google/fonts GitHub repository (raw.githubusercontent.com/google/fonts/main/ofl/<family>/).
Output (committed, so a normal build needs no network; fonts in public/fonts/flight/):

    BodoniModa-Regular.woff2 / BodoniModa-Italic.woff2    display, optical size pinned (OPSZ_DISPLAY), weight 400
    CormorantGaramond-Medium.woff2                         body serif, weight 500
    DMSans-Regular.woff2 / DMSans-SemiBold.woff2           UI sans, weights 400 / 600
    IBMPlexMono-Regular.woff2                              kickers and red-mark labels
public/fonts/licences/OFL-<family>.txt                     each licence, unchanged (kept out of fonts/flight so that folder holds only WOFF2)

Subset: Basic Latin, Latin-1, General Punctuation, typographic quotes and the arrows the design uses
(← ↑ → ↓ ↗ and the other diagonals), × and +. Vazirmatn (Persian) is not touched here: it stays the full file
in public/fonts/vazirmatn/.

Downloads go into a fresh temporary directory and are only read by fontTools (never executed).
"""
from __future__ import annotations

import io
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "fonts" / "flight"
LICENCES = ROOT / "public" / "fonts" / "licences"
RAW = "https://raw.githubusercontent.com/google/fonts/main/ofl/"

# Bodoni Moda's optical-size axis runs 6..96. The design's hairline, high-contrast display cut is the large end.
OPSZ_DISPLAY = 96
# DM Sans is used at 14-21 px: pin the text optical size.
OPSZ_TEXT = 14

UNICODES = (
    list(range(0x0020, 0x007F))      # Basic Latin
    + list(range(0x00A0, 0x0100))    # Latin-1 Supplement (includes · × « »)
    + list(range(0x2000, 0x2070))    # General Punctuation (quotes, dashes, ellipsis, nbsp variants)
    + [0x2190, 0x2191, 0x2192, 0x2193, 0x2196, 0x2197, 0x2198, 0x2199]  # arrows
    + [0x2212, 0x20AC]               # minus, euro
)

# (family dir in google/fonts, source file, axis pins, output name, licence file name)
JOBS = [
    ("bodonimoda", "BodoniModa[opsz,wght].ttf", {"opsz": OPSZ_DISPLAY, "wght": 400}, "BodoniModa-Regular", "OFL-bodoni-moda.txt"),
    ("bodonimoda", "BodoniModa-Italic[opsz,wght].ttf", {"opsz": OPSZ_DISPLAY, "wght": 400}, "BodoniModa-Italic", "OFL-bodoni-moda.txt"),
    ("cormorantgaramond", "CormorantGaramond[wght].ttf", {"wght": 500}, "CormorantGaramond-Medium", "OFL-cormorant-garamond.txt"),
    ("dmsans", "DMSans[opsz,wght].ttf", {"opsz": OPSZ_TEXT, "wght": 400}, "DMSans-Regular", "OFL-dm-sans.txt"),
    ("dmsans", "DMSans[opsz,wght].ttf", {"opsz": OPSZ_TEXT, "wght": 600}, "DMSans-SemiBold", "OFL-dm-sans.txt"),
    ("ibmplexmono", "IBMPlexMono-Regular.ttf", {}, "IBMPlexMono-Regular", "OFL-ibm-plex-mono.txt"),
]


def download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "tbbf-font-fetch"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - fixed https host
        return resp.read()


def build_font(data: bytes, pins: dict) -> bytes:
    font = TTFont(io.BytesIO(data))
    if pins and "fvar" in font:
        font = instancer.instantiateVariableFont(font, pins)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "case", "tnum", "lnum", "onum"]
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    opts.notdef_outline = True
    opts.drop_tables += ["DSIG"]
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=UNICODES)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    return buf.getvalue()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    LICENCES.mkdir(parents=True, exist_ok=True)
    cache: dict[str, bytes] = {}
    licences: dict[str, str] = {}
    with tempfile.TemporaryDirectory(prefix="tbbf-fonts-") as tmp:
        for family, src, pins, name, lic in JOBS:
            url = RAW + family + "/" + urllib.parse.quote(src)
            if url not in cache:
                cache[url] = download(url)
                (Path(tmp) / (family + "-" + str(len(cache)))).write_bytes(cache[url])
            woff2 = build_font(cache[url], pins)
            (OUT / f"{name}.woff2").write_bytes(woff2)
            print(f"{name}.woff2  {len(woff2):,} bytes")
            if lic not in licences:
                licences[lic] = download(RAW + family + "/OFL.txt").decode("utf-8")
                (LICENCES / lic).write_text(licences[lic], encoding="utf-8", newline="\n")
    print(f"wrote {len(JOBS)} fonts to {OUT.relative_to(ROOT)} and {len(licences)} licences to {LICENCES.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
