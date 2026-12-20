"""Check both desktop and mobile README images without network access."""

import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]


class ProfileImages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        if tag not in ("img", "source"):
            return
        attrs = dict(attrs)
        if "src" in attrs:
            self.urls.add(attrs["src"])
        for candidate in attrs.get("srcset", "").split(","):
            if candidate.strip():
                self.urls.add(candidate.split()[0])


class ProfileAssetTests(unittest.TestCase):
    def test_local_images(self):
        images = ProfileImages()
        images.feed((ROOT / "README.md").read_text(encoding="utf-8"))
        images.close()
        assets = {f"assets/{p.name}": p for p in (ROOT / "assets").iterdir() if p.is_file()}
        local = [urlsplit(url).path for url in images.urls if not urlsplit(url).netloc]
        self.assertTrue(local, "No local profile images found")
        for name in local:
            with self.subTest(image=name):
                # Compare names exactly, even on case-insensitive filesystems.
                self.assertIn(name, assets)
                path = assets[name]
                self.assertGreater(path.stat().st_size, 0)
                if path.suffix == ".svg":
                    self.assertEqual(ET.parse(path).getroot().tag, "{http://www.w3.org/2000/svg}svg")
