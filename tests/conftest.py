"""Session setup: build the site once into DIST (env TBBF_DIST or <repo>/dist) before any test reads it."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / 'src', ROOT / 'tests'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import support  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line('markers', 'browser: needs Playwright + Chromium')


@pytest.fixture(scope='session', autouse=True)
def built_site():
    support.build_site()
    return support.DIST
