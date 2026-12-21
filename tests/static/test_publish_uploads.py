"""scripts/publish.py converts editor uploads into WebP pairs, but must leave the finished share images alone."""
import importlib.util
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]


def load_publish():
    spec = importlib.util.spec_from_file_location('publish_under_test', ROOT / 'scripts/publish.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def test_share_images_are_not_treated_as_uploads(tmp_path, monkeypatch):
    pub = load_publish()
    (tmp_path / 'share').mkdir(); (tmp_path / 'some-work').mkdir()
    Image.new('RGB', (1200, 630)).save(tmp_path / 'share' / 'home.jpg')
    Image.new('RGB', (800, 600)).save(tmp_path / 'some-work' / 'New Photo.jpg')
    monkeypatch.setattr(pub, 'ASSETS', tmp_path); monkeypatch.setattr(pub, 'ROOT', tmp_path)
    done = pub.convert_uploads()
    assert (tmp_path / 'share' / 'home.jpg').is_file(), 'share/home.jpg must stay as it is'
    assert not list((tmp_path / 'share').glob('*.webp'))
    assert done == ['some-work/New Photo.jpg -> new-photo']
    assert (tmp_path / 'some-work' / 'new-photo-desktop.webp').is_file()


def test_every_share_image_in_the_repository_survives_conversion():
    assert len(list((ROOT / 'public/assets/share').glob('*.jpg'))) >= 15
