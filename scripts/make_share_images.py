"""Make the 1200x630 share images (og:image / twitter:image): public/assets/share/<key>.jpg, each <= 200 KB.

Keys (what flight.base.share(site, key) looks up): home, works, practice, about, contact, missing, writing, research, and
every work slug (the-black-bird, winter-road, unhappy-scenario, grave-machine, taroko-remixer, hamlet-pop-upper,
power-outage, deadsearch).

Sources, never generated artwork:
  * work slugs   the work's own still (content/works/<slug>.json flight.still, else the poster) from public/assets/<asset_slug>/,
                 fitted whole onto the work's paper colour with a margin.
  * writing      public/writing-assets/ten-research-poems-share.webp (already 1200x630) -> jpg.
  * research     the Taroko Remixer still on the research paper colour.
  * home, works  typographic card: the page title in Bodoni Moda over the site's own flock drawing (plate(0) from
                 public/js/20-field.js, executed in the page) on paper.
  * practice, about, contact, missing   typographic card: title + the site's own etching (flight.art.etch_path).
The typographic cards are rendered with Playwright from a small HTML page using the shipped fonts in public/fonts/flight.

Run:  python scripts/make_share_images.py [key ...]      (no keys = all). Needs Pillow + playwright (+ Chromium).
"""
from __future__ import annotations

import io
import json
import re
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from flight.art import etch_path  # noqa: E402

OUT = ROOT / "public" / "assets" / "share"
FONTS = ROOT / "public" / "fonts" / "flight"
W, H = 1200, 630
MAX_BYTES = 200 * 1024
PAPER = "#F3F0E7"
WORK_PAPERS = ["#11110F", "#14191C", "#F0DFCF", "#201F24", "#EFF1D5", "#E5DCC9", "#1F2024", "#E4E8E8"]
PAPERS = {"home": PAPER, "works": PAPER, "practice": "#F2EADC", "about": "#F3F0E7", "contact": "#F8EBD6", "missing": PAPER,
          "research": "#E3E9DF"}
ETCH = {"practice": 0, "about": 1, "contact": 7, "missing": 4}


def site() -> dict:
    return json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))


def works() -> list[dict]:
    return sorted((json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "content" / "works").glob("*.json")),
                  key=lambda w: w["order"])


def save_jpg(img: Image.Image, key: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    img = img.convert("RGB")
    assert img.size == (W, H), (key, img.size)
    for q in (88, 84, 80, 76, 72, 68, 62, 56):
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=q, optimize=True, progressive=True, subsampling=0 if q >= 80 else 2)
        if buf.tell() <= MAX_BYTES - 6 * 1024:
            break
    (OUT / f"{key}.jpg").write_bytes(buf.getvalue())
    print(f"  {key}.jpg  {buf.tell() // 1024} KB  q{q}")


def fit_on_paper(src: Path, paper: str, margin: int = 48) -> Image.Image:
    still = Image.open(src).convert("RGB")
    box_w, box_h = W - 2 * margin, H - 2 * margin
    scale = min(box_w / still.width, box_h / still.height)
    size = (round(still.width * scale), round(still.height * scale))
    still = still.resize(size, Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), paper)
    canvas.paste(still, ((W - size[0]) // 2, (H - size[1]) // 2))
    return canvas


def work_still(w: dict) -> Path:
    role = (w.get("flight") or {}).get("still", "poster")
    name = "poster" if role == "poster" else role if role.startswith("view-") else f"view-{role}"
    p = ROOT / "public" / "assets" / w["asset_slug"] / f"{name}-desktop.webp"
    if not p.is_file():
        p = ROOT / "public" / "assets" / w["asset_slug"] / "poster-desktop.webp"
    return p


# ---- typographic cards ------------------------------------------------------------------------------------------------
def plate_js() -> str:
    js = (ROOT / "public" / "js" / "20-field.js").read_text(encoding="utf-8")
    m = re.search(r"  function plate\(\) \{.*?\n  \}\n", js, re.S)
    if not m:
        raise SystemExit("could not find plate() in public/js/20-field.js")
    return m.group(0)


def card_html(key: str, s: dict) -> str:
    page = s["flight"]["pages"][key]
    lines = page["title_lines"]
    paper = PAPERS[key]
    kicker = " / ".join(page.get("kicker", [])) if key != "home" and key != "works" else ""
    lede = ""  # the home card keeps to the title and the flock; a lede over the birds would hurt legibility
    fonts = "".join(
        f"@font-face{{font-family:'{fam}';src:url('{(FONTS / f).as_uri()}') format('woff2');font-style:{st};font-weight:{wt}}}"
        for fam, f, st, wt in (("Bodoni Moda", "BodoniModa-Regular.woff2", "normal", 400),
                               ("Bodoni Moda", "BodoniModa-Italic.woff2", "italic", 400),
                               ("Cormorant Garamond", "CormorantGaramond-Medium.woff2", "normal", 500),
                               ("IBM Plex Mono", "IBMPlexMono-Regular.woff2", "normal", 400)))
    is_works = key == "works"
    size = 108 if is_works or key in ("practice", "missing") else 124

    def kw(x: str) -> str:  # Bodoni's capital W leaves a gap before the next letter; close it like the site does
        return '<span style="letter-spacing:-.16em">W</span>' + x[1:] if x.startswith("W") and len(x) > 1 else x
    l1, l2 = kw(lines[0]), (kw(lines[1]) if len(lines) > 1 else "")
    title = f'<span class="l1{" it" if is_works else ""}">{l1}</span>' + (f'<span class="l2">{l2}</span>' if l2 else "")
    art = ""
    script = ""
    if key in ("home", "works"):
        art = '<div id="flock"></div>'
        script = (f"<script>{plate_js()}\n"
                  "var L=plate();document.getElementById('flock').innerHTML=L.map(function(l){return '<svg viewBox=\"0 0 1440 940\">"
                  "<path fill=\"'+l[1]+'\" d=\"'+l[0]+'\"/></svg>'}).join('');</script>")
    else:
        art = (f'<svg id="etch" viewBox="0 0 600 600"><path fill="none" stroke="#A63320" stroke-opacity=".6" stroke-width="1.1" '
               f'd="{etch_path(ETCH[key])}"/></svg>')
    kick = f'<p class="k">{kicker}</p>' if kicker else '<p class="k">THE BLACK BIRD FIELD</p>' if key in ("home", "works") else ""
    foot = '<p class="u">theblackbirdfield.com</p>'
    return f"""<!doctype html><meta charset="utf-8"><style>{fonts}
html,body{{margin:0;width:{W}px;height:{H}px;background:{paper};overflow:hidden}}
body{{position:relative;color:#1B1C17;font-family:'Bodoni Moda',Georgia,serif}}
#flock{{position:absolute;left:0;top:-75px;width:1200px;height:783px}}
#flock svg{{position:absolute;inset:0;width:100%;height:100%}}
#etch{{position:absolute;right:16px;top:55px;width:520px;height:520px;overflow:visible}}
h1{{position:absolute;left:64px;top:{86 if key == 'home' else 70 if is_works else 112}px;margin:0;font:400 {size}px/1.03 'Bodoni Moda',Georgia,serif;letter-spacing:-.005em}}
h1 .l1,h1 .l2{{display:block}} h1 .l2,h1 .it{{font-style:italic}}
.k{{position:absolute;left:66px;top:56px;margin:0;font:400 15px/1 'IBM Plex Mono',monospace;color:#A63320;letter-spacing:.02em}}
.lede{{position:absolute;left:64px;top:372px;width:470px;margin:0;font:500 31px/1.28 'Cormorant Garamond',Georgia,serif}}
.u{{position:absolute;left:66px;bottom:44px;margin:0;font:400 14px/1 'IBM Plex Mono',monospace;color:#A63320;letter-spacing:.02em}}
</style>{art}{kick}<h1>{title}</h1>{f'<p class="lede">{lede}</p>' if lede else ''}{foot}{script}"""


def typographic(keys: list[str]) -> None:
    from playwright.sync_api import sync_playwright
    s = site()
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for key in keys:
            f = Path(tmp) / f"{key}.html"
            f.write_text(card_html(key, s), encoding="utf-8")
            page.goto(f.as_uri())
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(250)
            save_jpg(Image.open(io.BytesIO(page.screenshot(type="png"))), key)
        browser.close()


def main(argv: list[str]) -> None:
    ws = works()
    by_slug = {w["slug"]: w for w in ws}
    every = ["home", "works", "practice", "about", "contact", "missing", "writing", "research"] + [w["slug"] for w in ws]
    keys = argv or every
    unknown = [k for k in keys if k not in every]
    if unknown:
        raise SystemExit(f"unknown key(s) {unknown}; valid: {every}")
    print(f"writing {len(keys)} share image(s) to {OUT}")
    typo = [k for k in keys if k in ("home", "works", "practice", "about", "contact", "missing")]
    if typo:
        typographic(typo)
    for k in keys:
        if k in by_slug:
            w = by_slug[k]
            save_jpg(fit_on_paper(work_still(w), WORK_PAPERS[(w["order"] - 1) % 8]), k)
        elif k == "writing":
            src = Image.open(ROOT / "public" / "writing-assets" / "ten-research-poems-share.webp").convert("RGB")
            canvas = Image.new("RGB", (W, H), "#F7F1D9")
            scale = min(W / src.width, H / src.height)
            size = (round(src.width * scale), round(src.height * scale))
            canvas.paste(src.resize(size, Image.LANCZOS), ((W - size[0]) // 2, (H - size[1]) // 2))
            save_jpg(canvas, k)
        elif k == "research":
            tr = by_slug["taroko-remixer"]
            save_jpg(fit_on_paper(work_still(tr), PAPERS["research"]), k)


if __name__ == "__main__":
    main(sys.argv[1:])
