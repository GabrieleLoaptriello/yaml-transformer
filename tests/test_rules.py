"""Unit tests for the rule engine and each rule type."""

import pytest

from yaml_transformer.errors import (
    PathResolutionError,
    RuleValidationError,
)
from yaml_transformer.rules import apply_rules


@pytest.fixture
def data():
    return {
        "name": "my-service",
        "description": "old-service frontend",
        "status": "active",
        "tier": "free",
        "replicas": 3,
        "metadata": {"labels": {"env": "dev"}},
    }


@pytest.fixture
def array_data():
    return {
        "tags": ["dev", "test", "prod"],
        "containers": [
            {"name": "web", "image": "registry/web:1.0"},
            {"name": "api", "image": "registry/api:2.1"},
        ],
        "pods": [
            {"containers": [{"image": "a"}, {"image": "b"}]},
            {"containers": [{"image": "c"}]},
        ],
    }


class TestSubstituteRule:
    def test_replace_scalar(self, data):
        rules = [{"name": "s", "target": "status", "type": "substitute", "value": "migrated"}]
        assert apply_rules(data, rules)["status"] == "migrated"

    def test_replace_nested(self, data):
        rules = [
            {
                "name": "s",
                "target": "metadata.labels.env",
                "type": "substitute",
                "value": "prod",
            }
        ]
        assert apply_rules(data, rules)["metadata"]["labels"]["env"] == "prod"


class TestRegexReplaceRule:
    def test_replace_all_occurrences(self, data):
        rules = [
            {
                "name": "r",
                "target": "description",
                "type": "regex_replace",
                "pattern": "old-service",
                "replacement": "new-service",
            }
        ]
        assert apply_rules(data, rules)["description"] == "new-service frontend"

    def test_no_match_leaves_value_unchanged(self, data):
        rules = [
            {
                "name": "r",
                "target": "description",
                "type": "regex_replace",
                "pattern": "absent-pattern",
                "replacement": "x",
            }
        ]
        assert apply_rules(data, rules)["description"] == "old-service frontend"

    def test_regex_pattern(self, data):
        rules = [
            {
                "name": "r",
                "target": "name",
                "type": "regex_replace",
                "pattern": r"my-(\w+)",
                "replacement": r"our-\1",
            }
        ]
        assert apply_rules(data, rules)["name"] == "our-service"

    def test_non_string_value_fails(self, data):
        rules = [
            {
                "name": "r",
                "target": "replicas",
                "type": "regex_replace",
                "pattern": "a",
                "replacement": "b",
            }
        ]
        with pytest.raises(RuleValidationError, match="string values"):
            apply_rules(data, rules)


class TestMapRule:
    def test_value_in_mapping(self, data):
        rules = [
            {
                "name": "m",
                "target": "tier",
                "type": "map",
                "mapping": {"free": "basic", "premium": "enterprise"},
            }
        ]
        assert apply_rules(data, rules)["tier"] == "basic"

    def test_value_not_in_mapping_unchanged(self, data):
        rules = [
            {
                "name": "m",
                "target": "status",
                "type": "map",
                "mapping": {"free": "basic"},
            }
        ]
        assert apply_rules(data, rules)["status"] == "active"


class TestSequentialApplication:
    def test_rules_applied_in_order(self, data):
        rules = [
            {"name": "one", "target": "tier", "type": "substitute", "value": "premium"},
            {
                "name": "two",
                "target": "tier",
                "type": "map",
                "mapping": {"premium": "enterprise"},
            },
        ]
        assert apply_rules(data, rules)["tier"] == "enterprise"


class TestIndexTargeting:
    def test_substitute_at_index(self, array_data):
        rules = [
            {
                "name": "pin",
                "target": "containers[0].image",
                "type": "substitute",
                "value": "registry/web:2.0",
            }
        ]
        result = apply_rules(array_data, rules)["containers"]
        assert result[0]["image"] == "registry/web:2.0"
        assert result[1]["image"] == "registry/api:2.1"

    def test_negative_index(self, array_data):
        rules = [
            {
                "name": "last",
                "target": "containers[-1].image",
                "type": "substitute",
                "value": "registry/api:3.0",
            }
        ]
        result = apply_rules(array_data, rules)["containers"]
        assert result[1]["image"] == "registry/api:3.0"
        assert result[0]["image"] == "registry/web:1.0"

    def test_regex_replace_at_index(self, array_data):
        rules = [
            {
                "name": "re",
                "target": "containers[1].image",
                "type": "regex_replace",
                "pattern": r"registry/(.*)",
                "replacement": r"mirror/\1",
            }
        ]
        assert apply_rules(array_data, rules)["containers"][1]["image"] == (
            "mirror/api:2.1"
        )

    def test_out_of_range_index_fails(self, array_data):
        rules = [
            {
                "name": "bad",
                "target": "containers[5].image",
                "type": "substitute",
                "value": "x",
            }
        ]
        with pytest.raises(PathResolutionError, match="out of range"):
            apply_rules(array_data, rules)

    def test_index_on_mapping_fails(self, array_data):
        rules = [
            {
                "name": "bad",
                "target": "containers[0]",
                "type": "substitute",
                "value": "x",
            }
        ]
        array_data["containers"] = {"a": 1}
        with pytest.raises(PathResolutionError, match="not an array"):
            apply_rules(array_data, rules)


class TestWildcardFanOut:
    def test_map_over_scalar_array(self, array_data):
        rules = [
            {
                "name": "m",
                "target": "tags[*]",
                "type": "map",
                "mapping": {"dev": "prod"},
            }
        ]
        assert apply_rules(array_data, rules)["tags"] == ["prod", "test", "prod"]

    def test_substitute_over_object_field(self, array_data):
        rules = [
            {
                "name": "s",
                "target": "containers[*].image",
                "type": "substitute",
                "value": "rewritten",
            }
        ]
        result = apply_rules(array_data, rules)["containers"]
        assert [c["image"] for c in result] == ["rewritten", "rewritten"]

    def test_regex_replace_over_object_field(self, array_data):
        rules = [
            {
                "name": "re",
                "target": "containers[*].image",
                "type": "regex_replace",
                "pattern": "registry",
                "replacement": "mirror",
            }
        ]
        result = apply_rules(array_data, rules)["containers"]
        assert [c["image"] for c in result] == [
            "mirror/web:1.0",
            "mirror/api:2.1",
        ]

    def test_nested_wildcards(self, array_data):
        rules = [
            {
                "name": "nested",
                "target": "pods[*].containers[*].image",
                "type": "substitute",
                "value": "x",
            }
        ]
        result = apply_rules(array_data, rules)["pods"]
        assert result[0]["containers"] == [{"image": "x"}, {"image": "x"}]
        assert result[1]["containers"] == [{"image": "x"}]

    def test_wildcard_on_empty_array_is_noop(self, array_data):
        array_data["tags"] = []
        rules = [
            {
                "name": "m",
                "target": "tags[*]",
                "type": "map",
                "mapping": {"dev": "prod"},
            }
        ]
        assert apply_rules(array_data, rules)["tags"] == []

    def test_wildcard_on_non_array_fails(self, array_data):
        array_data["containers"] = "scalar"
        rules = [
            {
                "name": "bad",
                "target": "containers[*].image",
                "type": "substitute",
                "value": "x",
                "if_exists": True,
            }
        ]
        with pytest.raises(PathResolutionError, match="not an array"):
            apply_rules(array_data, rules)

    def test_key_walk_meets_array_fails(self, array_data):
        rules = [
            {
                "name": "bad",
                "target": "containers.name",
                "type": "substitute",
                "value": "x",
                "if_exists": True,
            }
        ]
        with pytest.raises(PathResolutionError, match="not a mapping"):
            apply_rules(array_data, rules)

    def test_sequential_rules_see_earlier_writes(self, array_data):
        rules = [
            {
                "name": "one",
                "target": "tags[*]",
                "type": "substitute",
                "value": "premium",
            },
            {
                "name": "two",
                "target": "tags[*]",
                "type": "map",
                "mapping": {"premium": "enterprise"},
            },
        ]
        assert apply_rules(array_data, rules)["tags"] == [
            "enterprise",
            "enterprise",
            "enterprise",
        ]


class TestIfExists:
    def test_missing_key_fails_by_default(self, array_data):
        array_data["containers"].append({"name": "sidecar"})
        rules = [
            {
                "name": "img",
                "target": "containers[*].image",
                "type": "substitute",
                "value": "x",
            }
        ]
        with pytest.raises(PathResolutionError, match="containers\[2\]"):
            apply_rules(array_data, rules)

    def test_if_exists_skips_missing_elements(self, array_data):
        array_data["containers"].append({"name": "sidecar"})
        rules = [
            {
                "name": "img",
                "target": "containers[*].image",
                "type": "substitute",
                "value": "rewritten",
                "if_exists": True,
            }
        ]
        result = apply_rules(array_data, rules)["containers"]
        assert result[0]["image"] == "rewritten"
        assert result[1]["image"] == "rewritten"
        assert "image" not in result[2]

    def test_if_exists_at_multiple_depths(self, array_data):
        array_data["pods"].append({"name": "bare-pod"})
        array_data["pods"][0]["containers"].append({"name": "no-image"})
        rules = [
            {
                "name": "deep",
                "target": "pods[*].containers[*].image",
                "type": "substitute",
                "value": "x",
                "if_exists": True,
            }
        ]
        result = apply_rules(array_data, rules)["pods"]
        assert result[0]["containers"][0]["image"] == "x"
        assert result[0]["containers"][1]["image"] == "x"
        assert "image" not in result[0]["containers"][2]
        assert result[1]["containers"][0]["image"] == "x"
        assert result[2] == {"name": "bare-pod"}

    def test_if_exists_missing_top_level_key_is_noop(self, array_data):
        rules = [
            {
                "name": "absent",
                "target": "absent.field",
                "type": "substitute",
                "value": "x",
                "if_exists": True,
            }
        ]
        result = apply_rules(array_data, rules)
        assert "absent" not in result

    def test_if_exists_false_is_strict(self, array_data):
        rules = [
            {
                "name": "absent",
                "target": "absent.field",
                "type": "substitute",
                "value": "x",
                "if_exists": False,
            }
        ]
        with pytest.raises(PathResolutionError, match="does not exist"):
            apply_rules(array_data, rules)

    def test_regex_replace_on_non_string_element_fails(self, array_data):
        array_data["containers"][0]["image"] = 42
        rules = [
            {
                "name": "re",
                "target": "containers[*].image",
                "type": "regex_replace",
                "pattern": "a",
                "replacement": "b",
                "if_exists": True,
            }
        ]
        with pytest.raises(RuleValidationError, match="containers\[0\].image"):
            apply_rules(array_data, rules)
