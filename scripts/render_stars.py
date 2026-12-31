"""Refresh the profile's star badges from GitHub's repository API."""
import subprocess
from pathlib import Path
from string import Template

PROJECTS = {
    "RAGFlow": "infiniflow/ragflow",
    "DeerFlow": "bytedance/deer-flow",
    "Relax": "redai-studio/Relax",
}


def format_count(count):
    if count < 0:
        raise ValueError("Star count cannot be negative")
    if count < 1000:
        return str(count)
    # Round to the nearest hundred without floating-point rounding at ties.
    whole, tenth = divmod((count + 50) // 100, 10)
    return f"{whole}.{tenth}k" if tenth else f"{whole}k"


def fetch_count(repo):
    result = subprocess.check_output(
        ["gh", "api", f"repos/{repo}", "--jq", ".stargazers_count"],
        text=True,
        timeout=20,
    )
    return int(result)


def refresh(output):
    template = Template(Path(__file__).with_name("stars.svg.in").read_text(encoding="utf-8"))
    # Resolve every count before replacing any badge.
    labels = {name: format_count(fetch_count(repo)) for name, repo in PROJECTS.items()}
    for name, count in labels.items():
        path = output / f"stars-{name.lower()}.svg"
        path.write_text(template.substitute(name=name, count=count), encoding="utf-8")
        print(f"{name}: {count}")


if __name__ == "__main__":
    refresh(Path.cwd())
