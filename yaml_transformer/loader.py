"""Loading and validation of input YAML and rules YAML files."""

from pathlib import Path

import yaml

from yaml_transformer.errors import FileLoadError, RuleValidationError
from yaml_transformer.paths import parse_path

REQUIRED_RULE_FIELDS = ("name", "target", "type")

SUPPORTED_RULE_TYPES = ("substitute", "regex_replace", "map")

REQUIRED_PARAMS_BY_TYPE = {
    "substitute": ("value",),
    "regex_replace": ("pattern", "replacement"),
    "map": ("mapping",),
}


def _load_yaml_file(path, kind):
    """Load a YAML file that must exist, reporting a clear error otherwise."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileLoadError(f"{kind} file not found: {path}")
    try:
        with file_path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle)
    except yaml.YAMLError as exc:
        raise FileLoadError(f"Could not parse {kind} file {path}: {exc}") from exc


def load_input(path):
    """Load the input YAML document."""
    return _load_yaml_file(path, "input")


def validate_rules(raw_rules):
    """Validate the rules structure and return it unchanged.

    Raises RuleValidationError for any structural problem.
    """
    if raw_rules is None:
        return []
    if not isinstance(raw_rules, list):
        raise RuleValidationError(
            "Rules file must contain a YAML list of rules, "
            f"got {type(raw_rules).__name__}"
        )
    for index, rule in enumerate(raw_rules, start=1):
        _validate_rule(rule, index)
    return raw_rules


def _validate_rule(rule, index):
    label = f"rule #{index}"
    if not isinstance(rule, dict):
        raise RuleValidationError(
            f"Invalid {label}: each rule must be a mapping, "
            f"got {type(rule).__name__}"
        )
    for field in REQUIRED_RULE_FIELDS:
        if field not in rule or rule[field] is None:
            raise RuleValidationError(
                f"Invalid {label}: missing required field '{field}'"
            )
    rule_type = rule["type"]
    if rule_type not in SUPPORTED_RULE_TYPES:
        raise RuleValidationError(
            f"Invalid {label} ('{rule['name']}'): unsupported rule type "
            f"'{rule_type}'. Supported types: {', '.join(SUPPORTED_RULE_TYPES)}"
        )
    for param in REQUIRED_PARAMS_BY_TYPE[rule_type]:
        if param not in rule or rule[param] is None:
            raise RuleValidationError(
                f"Invalid {label} ('{rule['name']}'): rule type "
                f"'{rule_type}' requires a '{param}' parameter"
            )
    if rule_type == "map" and not isinstance(rule["mapping"], dict):
        raise RuleValidationError(
            f"Invalid {label} ('{rule['name']}'): 'mapping' must be a "
            f"key-value table, got {type(rule['mapping']).__name__}"
        )
    if_exists = rule.get("if_exists")
    if if_exists is not None and not isinstance(if_exists, bool):
        raise RuleValidationError(
            f"Invalid {label} ('{rule['name']}'): 'if_exists' must be a "
            f"boolean, got {type(if_exists).__name__}"
        )
    # Validate target path grammar now so malformed paths are rejected
    # before any rule is applied. PathSyntaxError is a RuleValidationError
    # that names the rule and the offending path.
    parse_path(rule["target"], rule["name"])


def load_rules(path):
    """Load and validate the rules YAML file."""
    return validate_rules(_load_yaml_file(path, "rules"))
