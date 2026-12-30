"""Check the static examples against the offline experiments."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab_data import build
from app import __version__
from app.capacity import run_case
from app.compare import compare


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def check_review(page):
    cases = {case["name"]: case for case in compare()["cases"]}
    examples = re.findall(
        r'<details data-case="([^"]+)"><summary>(.*?)</summary>.*?'
        r'<p class="revision">(.*?)</p>', page, re.S
    )
    assert [name for name, *_ in examples] == ["never", "hold", "use-item"]
    for name, draft, revision in examples:
        case = cases[name]
        assert draft == case["draft"], name
        assert revision == case["outcomes"]["verify+critic"]["final"], name

    def score(strategy):
        return sum(c["outcomes"][strategy]["success"] for c in cases.values())

    assert f'Across {len(cases)} hints' in page
    assert f'<strong>{score("literal")} to {score("literal+critic")}</strong>' in page
    assert score("verify") == len(cases) and f'all {len(cases)} right' in page
    chart = read("docs/review-comparison.svg")
    scores = [score(s) for s in ("literal", "literal+critic", "verify", "verify+critic")]
    assert re.findall(r">(\d+)</text>", chart) == list(map(str, scores))


def check_capacity(page):
    results = run_case("interface", "tight")["outcomes"]
    rows = re.findall(r'<tr data-path="(\w+)">(.*?)</tr>', page, re.S)
    assert sorted(name for name, _ in rows) == sorted(results)
    for name, row in rows:
        expected = [str(results[name][k]) for k in ("agents", "calls", "specialists")]
        assert re.findall(r"<td>(.*?)</td>", row) == expected, name
    assert len({result["answer"] for result in results.values()}) == 1


def main():
    page = read("package.html")
    assert 'href="package.html"' in read("index.html")
    assert 'content="0;url=package.html"' in read("start.html")
    assert f"originmind=={__version__}" in page
    for path in re.findall(r'\]\(([^)]+)\)', read("README.md")):
        if ":" not in path:
            assert (ROOT / path.split("#")[0]).is_file(), path
    assert read("assets/js/content/experiments.js") == build(), "Run python tools/lab_data.py"
    assert 'href="lab.html"' in page and 'href="lab.html"' in read("index.html")
    for html in (read("index.html"), page, read("lab.html")):
        for path in re.findall(r'(?:src|href)="([^"#]+)"', html):
            if ":" not in path:
                assert (ROOT / path).is_file(), path

    features = read("assets/js/content/features.js")
    chapters = re.findall(r"'(\d\d-[a-z-]+)'", features)
    assert len(chapters) == 7
    for chapter in chapters:
        assert (ROOT / "docs" / f"{chapter}.md").is_file(), chapter
    check_review(page)
    check_capacity(page)
    print("Site links, review examples and capacity figures passed.")


if __name__ == "__main__":
    main()
