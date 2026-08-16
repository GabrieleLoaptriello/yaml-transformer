"""argparse-based CLI for the YAML transformer."""

import argparse
import sys

import yaml

from yaml_transformer import __version__
from yaml_transformer.errors import TransformerError
from yaml_transformer.loader import load_input, load_rules
from yaml_transformer.rules import apply_rules


def build_parser():
    parser = argparse.ArgumentParser(
        prog="yaml-transformer",
        description=(
            "Apply a declarative rules file to transform an input YAML file."
        ),
    )
    parser.add_argument("input", help="Path to the input YAML file")
    parser.add_argument("rules", help="Path to the rules YAML file")
    parser.add_argument(
        "--output",
        default=None,
        help="Optional path for the transformed YAML (defaults to stdout)",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def run(args):
    """Load, transform, and emit the document. Raises TransformerError."""
    input_data = load_input(args.input)
    rules = load_rules(args.rules)
    transformed = apply_rules(input_data, rules)

    document = yaml.safe_dump(
        transformed, default_flow_style=False, allow_unicode=True, sort_keys=False
    )
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(document)
    else:
        sys.stdout.write(document)
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except TransformerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
