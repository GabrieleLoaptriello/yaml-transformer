"""Rule engine applying validated rules sequentially to the input document."""

import re

from yaml_transformer.errors import RuleValidationError
from yaml_transformer.paths import format_location, resolve_path, set_path


def apply_rules(data, rules):
    """Apply ``rules`` in order to a copy of ``data`` and return the result."""
    result = data if data is not None else {}
    for rule in rules:
        result = apply_rule(result, rule)
    return result


def apply_rule(data, rule):
    """Apply a single validated rule to ``data`` and return the document.

    The target is resolved once into an ordered list of concrete locations
    (a singleton for wildcard-free paths, the wildcard fan-out otherwise);
    the rule's transform is applied in place to each matched location in
    document order, depth-first.
    """
    name = rule["name"]
    target = rule["target"]
    rule_type = rule["type"]
    if_exists = bool(rule.get("if_exists", False))

    matches = resolve_path(data, target, name, if_exists=if_exists)
    for location, current in matches:
        concrete_path = format_location(location)

        if rule_type == "substitute":
            new_value = rule["value"]
        elif rule_type == "regex_replace":
            new_value = _regex_replace(current, rule, name, concrete_path)
        elif rule_type == "map":
            mapping = rule["mapping"]
            new_value = mapping.get(current, current)
        else:  # pragma: no cover - guarded by validation
            raise RuleValidationError(
                f"Rule '{name}': unsupported rule type '{rule_type}'"
            )

        set_path(data, location, new_value)
    return data


def _regex_replace(current, rule, name, concrete_path):
    if not isinstance(current, str):
        raise RuleValidationError(
            f"Rule '{name}': regex_replace can only be applied to string "
            f"values, but target '{concrete_path}' has a "
            f"{type(current).__name__} value"
        )
    return re.sub(rule["pattern"], rule["replacement"], current)
