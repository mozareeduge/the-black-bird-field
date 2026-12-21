"""Asset and content facts kept from the v08 contract (they never depended on v08 markup)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_all_motion_assets_resolve_and_budget():
    for p in (ROOT / 'content/works').glob('*.json'):
        w = json.loads(p.read_text(encoding='utf-8')); m = w.get('motion') or {}
        if not m.get('enabled'):
            continue
        for key in ('desktop_file', 'mobile_file'):
            f = ROOT / 'public/assets' / w['asset_slug'] / m[key]
            assert f.is_file() and 0 < f.stat().st_size <= 1_500_000, f


def test_owner_locked_fallbacks():
    # Content half of the old test: the still used when motion is off stays the owner's choice.
    expected = {'winter-road': 'view-midpoint', 'unhappy-scenario': 'view-reconnecting', 'grave-machine': 'view-midpoint'}
    for slug, role in expected.items():
        w = json.loads((ROOT / f'content/works/{slug}.json').read_text(encoding='utf8'))
        assert w['motion']['fallback_role'] == role, slug


def test_taroke_desktop_capture_identity_glyph_is_normalized():
    from PIL import Image
    # Header reads "TAROKO REMIXER": the two O glyphs (4th and 6th letters) must match.
    # Boxes follow the v1.0.4 header layout recaptured from the live app on 2026-10-03.
    source = (58, 14, 69, 26); target = (77, 14, 88, 26)

    def mask(im, box): return [px > 80 for px in im.crop(box).convert('L').get_flattened_data()]

    def iou(a, b):
        inter = sum(x and y for x, y in zip(a, b)); union = sum(x or y for x, y in zip(a, b))
        return inter / union if union else 1.0
    for asset_slug in ['taroko-remixer', 'taroke-remixer']:
        d = ROOT / f'public/assets/{asset_slug}'
        if not d.is_dir():
            continue
        for name in ['poster-desktop.webp', 'view-first_change-desktop.webp', 'view-midpoint-desktop.webp', 'view-last_change-desktop.webp']:
            im = Image.open(d / name)
            assert iou(mask(im, source), mask(im, target)) >= .90, (asset_slug, name)
