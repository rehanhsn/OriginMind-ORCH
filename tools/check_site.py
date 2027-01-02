"""Check the static examples against the offline experiments."""
import json
import shutil
import subprocess
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab_data import build
from app.unseen_cases import PAIRS
from app.meaning import ACTION_GROUPS, verify_meaning
from app import __version__
from app.unseen import evaluate
from app.capacity import run_case
from app.compare import compare


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def check_cloudflare():
    config = json.loads(read("wrangler.jsonc"))
    assert config["name"] == "originmind-orch", "The default target must match the main Worker"
    secondary = config["env"]["secondary"]
    assert secondary["name"] == "originmind", "The secondary target must match the second Worker"
    assert "assets" not in secondary, "Both Workers must use the same public files"
    assert isinstance(config.get("previews"), dict), "Wrangler needs a previews block for branches"
    assert config["assets"]["directory"] == ".", "Keep the asset filter at the website root"
    rules = [line.strip() for line in read(".assetsignore").splitlines()
             if line.strip() and not line.startswith("#")]
    pages = ["index.html", "lab.html", "package.html", "start.html"]
    expected = {"!/" + page for page in pages} | {"!/assets/"}
    assert rules[0] == "/*" and set(rules[1:-1]) == expected and rules[-1] == "/assets/**/.*", (
        "Only website pages and public assets belong in the Cloudflare upload"
    )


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


def check_lab():
    node = shutil.which("node")
    if not node:
        print("Skipping the browser wording comparison. Install Node.js to run it.")
        return
    probes = []
    for case in PAIRS:
        task = case.task
        key, action = task.key, task.action
        drafts = [case.draft, case.draft.lower(), case.draft + "?",
                  case.draft + "\n", case.draft + "\u200b",
                  "x" * (task.max_chars - 1) + "\U0001f4cd"]
        if case.name.endswith("-valid"):
            for phrase in next((g for g in ACTION_GROUPS if action in g), (action,)):
                drafts.extend([f"{key}: {phrase.capitalize()}.", f"Use {key} to {phrase}.",
                               f"Press {key} twice to {phrase}.", f"{key}: {phrase}?"])
            drafts.extend([f"Press {key} to {action}.", f"Tap {key} twice to {action}.",
                           f"To {action}, use {key}!", f"{action} ({key})",
                           f"{action} with {key}", f"{key} will {action}",
                           f"Hit {key} to {action} then X."])
        for draft in drafts:
            probes.append([case.name.rsplit("-", 1)[0], draft, len(draft), bool(verify_meaning(task, draft))])

    script = """
    const {recognize, characterCount} = require('./assets/js/ui/wording.js');
    const probes = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    for (const [name, draft, length, expected] of probes) {
      require('assert').strictEqual(characterCount(draft), length, name + ' length');
      require('assert').strictEqual(recognize(experiments[name], draft), expected,
                                   name + ' ' + JSON.stringify(draft));
    }
    """
    subprocess.run([node, "-e", read("assets/js/content/experiments.js") + script],
                   cwd=ROOT, input=json.dumps(probes), text=True, check=True)
    print(f"Checked {len(probes)} browser decisions against Python.")


def main():
    check_cloudflare()
    page = read("package.html")
    # Install links follow the last published release during development.
    changelog = read("CHANGELOG.md")
    published = re.search(r"^## \[([0-9.]+)\]\(", changelog, re.M)[1]
    version, _, dev = __version__.partition(".dev")
    state = "In development" if dev else "Awaiting publication"
    assert __version__ == published or changelog.startswith(f"# Changelog\n\n## {version} · {state}")
    assert 'href="package.html"' in read("index.html")
    assert 'content="0;url=package.html"' in read("start.html")
    assert 'href="package.html#install"' in read("lab.html")
    assert page.count('id="install"') == 1
    assert f"https://pypi.org/project/originmind/{published}/" in page
    assert f"/releases/tag/v{published}" in page
    commands = re.findall(r'<div class="command"><code>(.*?)</code>', page)
    assert re.sub(r"</?span>", "", commands[0]) == f"python -m pip install originmind=={published}"
    sdk = "python -m originmind.examples.review"
    assert sdk in commands and "python -m originmind providers" in commands
    assert all(command == sdk or command.startswith("python -m originmind ") for command in commands[1:])
    # The release tag predates the guide's public install instructions.
    for lesson in ("README.md", "42-sdk.md", "45-provider-comparison.md"):
        assert f"/blob/main/docs/{lesson}" in page and (ROOT / "docs" / lesson).is_file()
    assert f"/blob/v{published}/docs/" in read("assets/js/globe/atlas.js")
    assert "python -m originmind unseen --case " in read("assets/js/ui/lab.js")
    routed = evaluate(pairs=True)["wording"]["routed"]
    assert f'<strong>{routed["preserved"]} of {routed["valid"]}</strong>' in page
    for path in re.findall(r'\]\(([^)]+)\)', read("README.md")):
        if ":" not in path:
            assert (ROOT / path.split("#")[0]).is_file(), path
    assert read("assets/js/content/experiments.js") == build(), "Run python tools/lab_data.py"
    assert 'href="lab.html"' in page and 'href="lab.html"' in read("index.html")
    for html in (read("index.html"), page, read("lab.html")):
        assert f"v{published}" in html
        for path in re.findall(r'(?:src|href)="([^"#]+)"', html):
            if ":" not in path:
                assert (ROOT / path).is_file(), path

    features = read("assets/js/content/features.js")
    chapters = re.findall(r"'(\d\d-[a-z-]+)'", features)
    assert len(chapters) == 7
    for chapter in chapters:
        assert (ROOT / "docs" / f"{chapter}.md").is_file(), chapter
    check_lab()
    check_review(page)
    check_capacity(page)
    print("Site links, review examples and capacity figures passed.")


if __name__ == "__main__":
    main()
