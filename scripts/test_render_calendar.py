"""Run with python3 -m unittest discover -s scripts."""

import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta

from render_calendar import render


def calendar_cells(length):
    # Start on a Sunday and cover both leap day and the turn of the year.
    start = date(2023, 12, 31)
    return [
        f'<td data-date="{start + timedelta(days=i)}" data-ix="{i // 7}" '
        f'data-level="{i % 5}"></td>'
        for i in range(length)
    ]


class CalendarTests(unittest.TestCase):
    def test_last_date_must_match_the_graph_even_in_a_partial_week(self):
        graph = '<div class="js-calendar-graph graph-canvas" data-to="2025-01-04 23:59:59 UTC">'
        cells = calendar_cells(371)
        with self.assertRaisesRegex(ValueError, "Expected calendar through 2025-01-04"):
            render(graph + "".join(cells[:-1]) + "</div>")
        svg = render(graph + "".join(cells) + "</div>")
        self.assertIn('data-date="2025-01-04"', svg)

    def test_weekday_rows_and_contribution_levels(self):
        cells = calendar_cells(371)
        # GitHub sends a row of Sundays, then Mondays, and so on.
        html = "".join("".join(cells[row::7]) for row in range(7))
        root = ET.fromstring(render(html))
        rects = root.findall("{*}rect")
        self.assertEqual(len(rects), 371)
        by_date = {r.get("data-date"): r for r in rects}
        self.assertEqual(len(by_date), 371)
        for day, x, y, level in [
            ("2023-12-31", 6, 21, "d0"),
            ("2024-01-01", 6, 37, "d1"),
            ("2024-01-03", 6, 69, "d3"),
            ("2024-01-04", 6, 85, "d4"),
            ("2024-01-06", 6, 117, "d1"),
            ("2024-01-07", 22, 21, "d2"),
            ("2024-02-29", 134, 85, "d0"),
            ("2025-01-04", 838, 117, "d0"),
        ]:
            with self.subTest(day=day):
                rect = by_date[day]
                self.assertEqual((int(rect.get("x")), int(rect.get("y"))), (x, y))
                self.assertEqual(rect.get("class"), level)
        self.assertEqual({r.get("class") for r in rects}, {"d0", "d1", "d2", "d3", "d4"})

    def test_partial_final_week_does_not_fill_future_days(self):
        for length in range(365, 372):
            with self.subTest(length=length):
                root = ET.fromstring(render("".join(calendar_cells(length))))
                self.assertEqual(len(root.findall("{*}rect")), length)
                self.assertEqual(len(root.findall('{*}rect[@x="838"]')), length - 364)

    def test_rejects_bad_input_before_replacing_the_graph(self):
        cells = calendar_cells(371)
        html = "".join(cells)
        for problem, source in {
            "empty": "",
            "truncated": "".join(cells[:364]),
            "duplicate": html + cells[0],
            "missing day": html.replace(cells[60], ""),
            "wrong column": html.replace('data-ix="0"', 'data-ix="1"', 1),
            "invalid level": html.replace('data-level="0"', 'data-level="5"', 1),
        }.items():
            with self.subTest(problem=problem), self.assertRaises(ValueError):
                render(source)
