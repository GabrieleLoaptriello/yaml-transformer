"""Unit tests for rule loading and validation."""

import pytest

from yaml_transformer.errors import RuleValidationError
from yaml_transformer.loader import validate_rules


class TestRuleSchemaValidation:
    def test_valid_rules_pass(self):
        rules = [
            {
                "name": "s",
                "target": "a",
                "type": "substitute",
                "value": 1,
            },
            {
                "name": "r",
                "target": "a",
                "type": "regex_replace",
                "pattern": "x",
                "replacement": "y",
            },
            {"name": "m", "target": "a", "type": "map", "mapping": {"a": "b"}},
        ]
        assert validate_rules(rules) == rules

    def test_empty_rules_allowed(self):
        assert validate_rules([]) == []

    def test_none_rules_allowed(self):
        assert validate_rules(None) == []

    def test_non_list_rejected(self):
        with pytest.raises(RuleValidationError, match="list of rules"):
            validate_rules({"name": "s"})

    def test_non_mapping_rule_rejected(self):
        with pytest.raises(RuleValidationError, match="each rule must be a mapping"):
            validate_rules(["just-a-string"])

    @pytest.mark.parametrize("field", ["name", "target", "type"])
    def test_missing_required_field(self, field):
        rule = {"name": "s", "target": "a", "type": "substitute", "value": 1}
        del rule[field]
        with pytest.raises(RuleValidationError, match=f"missing required field '{field}'"):
            validate_rules([rule])

    def test_unsupported_rule_type_rejected(self):
        rule = {"name": "s", "target": "a", "type": "delete"}
        with pytest.raises(RuleValidationError, match="unsupported rule type 'delete'"):
            validate_rules([rule])

    def test_missing_type_parameter_rejected(self):
        rule = {"name": "s", "target": "a", "type": "substitute"}
        with pytest.raises(RuleValidationError, match="requires a 'value' parameter"):
            validate_rules([rule])

    def test_non_dict_mapping_rejected(self):
        rule = {"name": "m", "target": "a", "type": "map", "mapping": ["a", "b"]}
        with pytest.raises(RuleValidationError, match="'mapping' must be a key-value table"):
            validate_rules([rule])


class TestIfExistsValidation:
    def test_boolean_if_exists_accepted(self):
        rules = [
            {
                "name": "s",
                "target": "a[*].b",
                "type": "substitute",
                "value": 1,
                "if_exists": True,
            }
        ]
        assert validate_rules(rules) == rules

    def test_non_boolean_if_exists_rejected(self):
        rule = {
            "name": "s",
            "target": "a",
            "type": "substitute",
            "value": 1,
            "if_exists": "yes",
        }
        with pytest.raises(RuleValidationError, match="'if_exists' must be a boolean"):
            validate_rules([rule])

    def test_integer_if_exists_rejected(self):
        rule = {
            "name": "s",
            "target": "a",
            "type": "substitute",
            "value": 1,
            "if_exists": 1,
        }
        with pytest.raises(RuleValidationError, match="'if_exists' must be a boolean"):
            validate_rules([rule])


class TestTargetPathValidation:
    def test_index_and_wildcard_targets_accepted(self):
        rules = [
            {"name": "a", "target": "spec.containers[0].image", "type": "substitute", "value": 1},
            {"name": "b", "target": "a[*].b[*].c", "type": "substitute", "value": 1},
            {"name": "c", "target": "items[-1].name", "type": "substitute", "value": 1},
        ]
        assert validate_rules(rules) == rules

    def test_bracket_in_key_position_rejected(self):
        rule = {"name": "a", "target": "weird[key].field", "type": "substitute", "value": 1}
        with pytest.raises(RuleValidationError, match=r"weird\[key\]"):
            validate_rules([rule])

    def test_bracket_after_dot_rejected(self):
        rule = {"name": "a", "target": "containers.[0].image", "type": "substitute", "value": 1}
        with pytest.raises(RuleValidationError, match=r"containers\.\[0\]"):
            validate_rules([rule])

    def test_unclosed_bracket_rejected(self):
        rule = {"name": "a", "target": "a[0.b", "type": "substitute", "value": 1}
        with pytest.raises(RuleValidationError, match="unclosed"):
            validate_rules([rule])
