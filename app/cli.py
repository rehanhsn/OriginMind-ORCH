"""Run OriginMind's offline lessons and project tools."""
import argparse
from contextlib import nullcontext
from importlib import import_module
import sys

from . import __version__
from .metrics import measure


COMMANDS = {
    "doctor": ("doctor", "Check the installation and preview project test discovery offline"),
    "run": ("route", "Choose and run a supported workflow"),
    "plan": ("plan", "Preview a task plan or run its steps"),
    "team": ("team", "Try the writer, critic and verifier"),
    "benchmark": ("benchmark", "Compare four review strategies"),
    "compare": ("compare", "Measure the value of independent review on fresh hints"),
    "unseen": ("unseen", "Test routing on new tasks and unfamiliar wording"),
    "live-routing": ("live_routing", "Compare local and model routing on one hint (offline by default)"),
    "providers": ("provider_comparison", "Grade paired model drafts on fixed tasks (offline by default)"),
    "project-routing": ("project_routing", "Compare repair strategies on trusted Python projects"),
    "reliability": ("reliability", "Measure confidence, extra review and bounded recovery"),
    "capacity": ("capacity", "Measure unused branch budgets on matched portfolio briefs"),
    "delegate": ("delegate", "Build a team for a portfolio brief"),
    "integrate": ("integrate", "Check a shared API contract"),
    "project": ("project", "Inspect a Python project and review tested patches"),
    "workspace": ("workspace", "Inspect saved project revisions"),
    "evaluate": ("evaluate", "Evaluate agent results"),
    "learning": ("learning_eval", "Compare six learning strategies"),
}
EXAMPLES = ("project", "diagnose", "checkout", "packing", "shipping", "edges", "repair", "transfer")


def example(argv):
    parser = argparse.ArgumentParser(prog="originmind example", description="Run a free scripted example.")
    parser.add_argument("name", choices=EXAMPLES)
    name = parser.parse_args(argv).name
    package = "examples" if __package__ == "app" else f"{__package__}.examples"
    module = import_module(f"{package}.{name}")
    action = module.demo if name in ("project", "transfer") else module.main
    return action() or 0


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(
        prog="originmind", description=__doc__, allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Try: originmind example repair\nUse originmind COMMAND --help for options.")
    parser.add_argument("--version", action="version", version=f"OriginMind {__version__}")
    metrics = parser.add_mutually_exclusive_group()
    metrics.add_argument("--metrics", action="store_true", help="Show time, tokens and API cost on stderr")
    metrics.add_argument("--metrics-json", action="store_true", help="Write metrics as the final line on stderr")
    choices = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)
    choices.add_parser("example", help="Run a scripted example with real local checks")
    for name, (_, description) in COMMANDS.items():
        choices.add_parser(name, help=description)
    if not args:
        parser.print_help()
        return 0
    # Each existing command owns its arguments, help, validation and exit status.
    end = 2 if args[0] in ("--metrics", "--metrics-json") else 1
    options = parser.parse_args(args[:end])
    command = options.command
    context = (measure(command, as_json=options.metrics_json)
               if options.metrics or options.metrics_json else nullcontext())
    with context:
        if command == "example":
            return example(args[end:])
        module = import_module(f".{COMMANDS[command][0]}", __package__)
        return module.main(args[end:], prog=f"originmind {command}") or 0
