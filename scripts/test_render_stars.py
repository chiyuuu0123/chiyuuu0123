import subprocess
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from render_stars import PROJECTS, format_count, refresh


class StarTests(unittest.TestCase):
    def test_compact_labels(self):
        for count, label in [
            (0, "0"), (751, "751"), (999, "999"), (1000, "1k"),
            (1050, "1.1k"), (97329, "97.3k"), (99950, "100k"),
        ]:
            with self.subTest(count=count):
                self.assertEqual(format_count(count), label)
        with self.assertRaises(ValueError):
            format_count(-1)

    def test_each_project_has_a_matching_badge_and_link(self):
        readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
        counts = {"infiniflow/ragflow": 97329, "bytedance/deer-flow": 87914, "redai-studio/Relax": 751}
        base = "https://raw.githubusercontent.com/chiyuuu0123/chiyuuu0123/calendar"
        with TemporaryDirectory() as tmp, patch("render_stars.fetch_count", side_effect=counts.get):
            refresh(Path(tmp))
            for name, repo in PROJECTS.items():
                filename = f"stars-{name.lower()}.svg"
                self.assertIn(
                    f'href="https://github.com/{repo}"><img align="right" src="{base}/{filename}"',
                    readme,
                )
                svg = ET.parse(Path(tmp) / filename)
                label = format_count(counts[repo])
                self.assertEqual(svg.findtext("{*}text"), label)
                self.assertEqual(svg.findtext("{*}title"), f"{name} · {label} stars")

    def test_timeout_keeps_the_previous_badges(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch("render_stars.fetch_count", return_value=700):
                refresh(folder)
            before = {p: p.read_bytes() for p in folder.iterdir()}
            replies = [800, subprocess.TimeoutExpired("gh", 20)]
            with patch("render_stars.fetch_count", side_effect=replies):
                with self.assertRaises(subprocess.TimeoutExpired):
                    refresh(folder)
            self.assertEqual({p: p.read_bytes() for p in folder.iterdir()}, before)
