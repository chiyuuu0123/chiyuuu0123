"""Render GitHub's public contribution cells in the profile's blue palette."""
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from string import Template
from urllib.request import urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.expected_end = None

    def handle_starttag(self, tag, attrs):
        if tag == "div":
            container = dict(attrs)
            if "js-calendar-graph" in container.get("class", "").split() and "data-to" in container:
                self.expected_end = date.fromisoformat(container["data-to"][:10])
            return
        if tag != "td":
            return
        cell = dict(attrs)
        if "data-date" not in cell:
            return
        day = date.fromisoformat(cell["data-date"])
        week = int(cell["data-ix"])
        level = int(cell["data-level"])
        if day in self.days or level not in range(5):
            raise ValueError(f"Invalid calendar cell for {day}")
        self.days[day] = (week, level)


def render(html):
    calendar = Calendar()
    calendar.feed(html)
    calendar.close()
    days = calendar.days
    # A rolling year begins on Sunday and ends on the current weekday.
    if not 365 <= len(days) <= 371:
        raise ValueError(f"Incomplete calendar ({len(days)} dates)")
    start, end = min(days), max(days)
    # Losing the last few cells can still leave 365 or more consecutive dates.
    if calendar.expected_end is not None and end != calendar.expected_end:
        raise ValueError(f"Expected calendar through {calendar.expected_end}, got {end}")
    if start.weekday() != 6 or (end - start).days + 1 != len(days):
        raise ValueError("Calendar dates are not a continuous range starting on Sunday")
    cells = []
    for day, (week, level) in sorted(days.items()):
        column, row = divmod((day - start).days, 7)
        if column != week:
            raise ValueError(f"Unexpected week for {day}")
        cells.append(
            f'<rect x="{6 + 16 * week}" y="{21 + 16 * row}" width="12" height="12" '
            f'rx="2.5" class="d{level}" data-date="{day}"/>'
        )
    template = Template(Path(__file__).with_name("tide.svg.in").read_text(encoding="utf-8"))
    return template.substitute(start=start, end=end, cells="\n".join(cells))


if __name__ == "__main__":
    with urlopen("https://github.com/users/chiyuuu0123/contributions", timeout=20) as response:
        svg = render(response.read().decode("utf-8"))
    Path("tide.svg").write_text(svg, encoding="utf-8")
