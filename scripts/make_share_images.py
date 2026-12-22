"""Make the 1200x630 share images (og:image / twitter:image): public/assets/share/<key>.jpg, each <= 200 KB.

Keys (what flight.base.share(site, key) looks up): home, works, practice, about, contact, missing, writing, research, and
every work slug (content/works/*.json).

Every card is typography on the page's paper with the site's own drawing; nothing is generated artwork.
  * home, works                        the broken-ink field (flight.ink.field_html).
  * practice, about, contact, research the page's drawing (flight.ink.drawing_html).
  * writing                            the glass frog (flight.frog) with the English and Persian titles.
  * missing                            type only.
  * work slugs                         the work's drawing (flight.ink.drawing_html) on the work's paper. A work without
                                       a drawing gets a type-only card.
The cards are rendered with Playwright from a small HTML page using the shipped fonts.

Run:  python scripts/make_share_images.py [key ...]      (no keys = all). Needs Pillow + playwright (+ Chromium).
"""
from __future__ import annotations

import html
import io
import json
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from flight import ink  # noqa: E402
from flight.frog import frog_svg  # noqa: E402

OUT = ROOT / "public" / "assets" / "share"
FONTS = ROOT / "public" / "fonts"
W, H = 1200, 630
MAX_BYTES = 200 * 1024
INK, RED = "#1B1C17", "#A63320"
DARK_INK, DARK_RED = "#F6F2E7", "#FF9175"
PAPER = "#F3F0E7"
WORK_PAPERS = ["#11110F", "#14191C", "#F0DFCF", "#201F24", "#EFF1D5", "#E5DCC9", "#1F2024", "#E4E8E8"]
DARK = {"#11110F", "#14191C", "#201F24", "#1F2024"}
PAPERS = {"home": PAPER, "works": PAPER, "practice": "#F2EADC", "about": PAPER, "contact": "#F8EBD6", "missing": PAPER,
          "research": "#E3E9DF", "writing": "#F7F1D9"}
PAGES = ["home", "works", "practice", "about", "contact", "missing", "writing", "research"]


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def works() -> list[dict]:
    return sorted((read(p) for p in (ROOT / "content" / "works").glob("*.json")), key=lambda w: w["order"])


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


def fonts_css() -> str:
    faces = (("Bodoni Moda", "flight/BodoniModa-Regular.woff2", "normal", "400"),
             ("Bodoni Moda", "flight/BodoniModa-Italic.woff2", "italic", "400"),
             ("Cormorant Garamond", "flight/CormorantGaramond-Medium.woff2", "normal", "500"),
             ("DM Sans", "flight/DMSans-Regular.woff2", "normal", "400"),
             ("IBM Plex Mono", "flight/IBMPlexMono-Regular.woff2", "normal", "400"),
             ("Vazirmatn", "vazirmatn/Vazirmatn-wght.woff2", "normal", "100 900"))
    return "".join(f"@font-face{{font-family:'{fam}';src:url('{(FONTS / f).as_uri()}') format('woff2');"
                   f"font-style:{st};font-weight:{wt}}}" for fam, f, st, wt in faces)


def kern_w(text: str) -> str:
    """Bodoni's capital W leaves a gap before the next letter; close it like the site does."""
    t = html.escape(text)
    return '<span class="kw">W</span>' + t[1:] if t.startswith("W") and len(t) > 1 else t


def card(key: str, lines: list[str], *, italic: tuple[bool, ...] = (False, True), art: str = "", kicker: str = "",
         under: str = "") -> dict:
    return {"key": key, "lines": lines, "italic": italic, "art": art, "kicker": kicker, "under": under}


def specs() -> dict[str, dict]:
    pages = read(ROOT / "content" / "site.json")["flight"]["pages"]
    writing = read(ROOT / "content" / "writing" / "ten-research-poems.json")["flight"]["intro"]
    research = read(ROOT / "content" / "research" / "taroko-gorge-ecosystem.json")["flight"]["intro"]

    def kick(key: str) -> str:
        return " / ".join(pages[key].get("kicker", []))

    def field(kind: str) -> str:
        return f'<div class="field">{ink.field_html(kind)}</div>'

    def drawing(slug: str) -> str:
        return f'<div class="art">{ink.drawing_html(slug)}</div>' if ink.has_drawing(slug) else ""

    out = {
        "home": card("home", pages["home"]["title_lines"], art=field("home")),
        "works": card("works", pages["works"]["title_lines"], italic=(True,), art=field("works")),
        "practice": card("practice", pages["practice"]["title_lines"], art=drawing("practice"), kicker=kick("practice")),
        "about": card("about", pages["about"]["title_lines"], art=drawing("about"), kicker=kick("about"),
                      under=f'<p class="by">{html.escape(pages["about"].get("byline", ""))}</p>'),
        "contact": card("contact", pages["contact"]["title_lines"], italic=(False, False), art=drawing("contact"),
                        kicker=kick("contact")),
        "missing": card("missing", pages["missing"]["title_lines"], kicker=kick("missing")),
        "writing": card("writing", writing["title_lines"], art=f'<div class="art">{frog_svg()}</div>',
                        kicker=" / ".join(writing["kicker"]),
                        under=f'<p class="fa" lang="fa" dir="rtl">{html.escape(writing["title_fa"])}</p>'),
        "research": card("research", research["title_lines"], art=drawing("research"), kicker=research["kicker"][0]),
    }
    for w in works():
        lines = (w.get("flight") or {}).get("title_lines") or w.get("title_parts") or [w["title"]]
        out[w["slug"]] = card(w["slug"], lines, art=drawing(w["slug"]))
        out[w["slug"]]["paper"] = WORK_PAPERS[(w["order"] - 1) % 8]
    return out


def card_html(c: dict) -> str:
    paper = c.get("paper") or PAPERS[c["key"]]
    ink_c, red = (DARK_INK, DARK_RED) if paper in DARK else (INK, RED)
    title = "".join(f'<span class="{"it" if it else "up"}">{kern_w(line)}</span>'
                    for line, it in zip(c["lines"], c["italic"]))
    kicker = f'<p class="k">{html.escape(c["kicker"])}</p>' if c["kicker"] else ""
    # the title column never reaches the drawing box; without a drawing it may use the whole card
    column = 486 if c["art"] else 1072
    return f"""<!doctype html><meta charset="utf-8"><style>{fonts_css()}
html,body{{margin:0;width:{W}px;height:{H}px;background:{paper};overflow:hidden}}
body{{position:relative;color:{ink_c};font-family:'DM Sans',sans-serif}}
.field{{position:absolute;left:0;top:-75px;width:1200px;height:783px}}
.field .ink-field,.field svg{{display:block;width:100%;height:100%}}
.field svg.ink-touch,.art svg.ink-touch{{display:none}}
.art{{position:absolute;left:600px;top:55px;width:540px;height:520px}}
.art .ink-drawing,.art svg{{display:block;width:100%;height:100%;overflow:visible}}
.ink-drawing path{{fill:none;stroke:{red};stroke-linecap:round;stroke-linejoin:round}}
.copy{{position:absolute;left:64px;top:96px;height:420px;width:{column}px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start}}
h1{{margin:0;font:400 116px/1.06 'Bodoni Moda',Georgia,serif;letter-spacing:-.005em;white-space:nowrap}}
h1 span{{display:block}} h1 .it{{font-style:italic}} h1 .kw{{display:inline;letter-spacing:-.16em}}
.k{{position:absolute;left:66px;top:52px;margin:0;font:400 22px/1 'IBM Plex Mono',monospace;color:{red}}}
.by{{margin:22px 0 0;white-space:nowrap;font:400 26px/1.3 'DM Sans',sans-serif}}
.fa{{margin:22px 0 0;font:500 46px/1.5 'Vazirmatn',Tahoma,sans-serif}}
.u{{position:absolute;left:66px;bottom:36px;margin:0 0 0 -14px;padding:8px 14px;background:{paper};box-shadow:0 0 18px 12px {paper};font:400 24px/1 'DM Sans',sans-serif;color:{red}}}
</style>{c["art"]}{kicker}<div class="copy"><h1>{title}</h1>{c["under"]}</div><p class="u">theblackbirdfield.com</p>"""


# Shrink the title until it fits its column, then report anything that crosses it or leaves the card.
FIT_JS = """() => {
  const copy = document.querySelector('.copy'), h1 = copy.querySelector('h1');
  const widest = () => Math.max(...[...h1.children].map(s => { const r = document.createRange(); r.selectNodeContents(s);
    return r.getBoundingClientRect().width; }));
  let size = 116;
  while (size > 56 && widest() > copy.clientWidth - 6) h1.style.fontSize = (size -= 2) + 'px';
  // the site's hairlines vanish in a small link preview, so they are drawn heavier here
  document.querySelectorAll('.ink-drawing path').forEach(p => p.setAttribute('stroke-width', p.getAttribute('stroke-width') * 1.5));
  const boxes = [...document.querySelectorAll('.art path, .art use')].map(p => p.getBoundingClientRect()).filter(b => b.width || b.height);
  const right = 64 + widest();
  const notes = [];
  if (boxes.length) {
    const l = Math.min(...boxes.map(b => b.left)), r = Math.max(...boxes.map(b => b.right));
    const t = Math.min(...boxes.map(b => b.top)), b = Math.max(...boxes.map(b => b.bottom));
    if (l < right + 16) notes.push('drawing reaches the title');
    if (r > 1200 || b > 630 || t < 0) notes.push('drawing leaves the card');
  }
  return {size, notes};
}"""


def render(keys: list[str]) -> None:
    from playwright.sync_api import sync_playwright
    all_specs = specs()
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for key in keys:
            f = Path(tmp) / f"{key}.html"
            f.write_text(card_html(all_specs[key]), encoding="utf-8")
            page.goto(f.as_uri())
            page.evaluate("document.fonts.ready")
            fit = page.evaluate(FIT_JS)
            page.wait_for_timeout(150)
            for note in fit["notes"]:
                print(f"  WARNING {key}: {note}")
            save_jpg(Image.open(io.BytesIO(page.screenshot(type="png"))), key)
        browser.close()


def main(argv: list[str]) -> None:
    every = PAGES + [w["slug"] for w in works()]
    keys = argv or every
    unknown = [k for k in keys if k not in every]
    if unknown:
        raise SystemExit(f"unknown key(s) {unknown}; valid: {every}")
    print(f"writing {len(keys)} share image(s) to {OUT}")
    render(keys)


if __name__ == "__main__":
    main(sys.argv[1:])
