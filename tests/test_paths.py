"""Unit tests for path tokenization, resolution, and write-back."""

import pytest

from yaml_transformer.errors import PathResolutionError, PathSyntaxError
from yaml_transformer.paths import (
    Index,
    Key,
    Wildcard,
    format_location,
    parse_path,
    resolve_path,
    set_path,
)


def values_of(result):
    return [value for _, value in result]


@pytest.fixture
def data():
    return {
        "name": "top",
        "metadata": {
            "labels": {
                "env": "dev",
            },
        },
    }


class TestParsePath:
    def test_plain_keys(self):
        assert parse_path("a.b.c") == [Key("a"), Key("b"), Key("c")]

    def test_single_key(self):
        assert parse_path("a") == [Key("a")]

    def test_index(self):
        assert parse_path("a[3]") == [Key("a"), Index(3)]

    def test_negative_index(self):
        assert parse_path("a[-1]") == [Key("a"), Index(-1)]

    def test_wildcard(self):
        assert parse_path("a[*]") == [Key("a"), Wildcard()]

    def test_index_mid_path(self):
        assert parse_path("spec.containers[0].image") == [
            Key("spec"),
            Key("containers"),
            Index(0),
            Key("image"),
        ]

    def test_wildcard_mid_path(self):
        assert parse_path("containers[*].image") == [
            Key("containers"),
            Wildcard(),
            Key("image"),
        ]

    def test_mixed_wildcard_and_index(self):
        assert parse_path("a[*].b[2].c[*]") == [
            Key("a"),
            Wildcard(),
            Key("b"),
            Index(2),
            Key("c"),
            Wildcard(),
        ]

    def test_bracket_in_key_position_rejected(self):
        with pytest.raises(PathSyntaxError, match="key position"):
            parse_path("weird[key].field", "r1")

    def test_leading_bracket_rejected(self):
        with pytest.raises(PathSyntaxError, match="key position"):
            parse_path("[0].field", "r1")

    def test_bracket_after_dot_rejected(self):
        with pytest.raises(PathSyntaxError):
            parse_path("containers.[0].image", "r1")

    def test_unclosed_bracket_rejected(self):
        with pytest.raises(PathSyntaxError, match="unclosed"):
            parse_path("a[0.b", "r1")

    def test_non_integer_content_rejected(self):
        with pytest.raises(PathSyntaxError, match="must be an integer or '\\*'"):
            parse_path("a[x]", "r1")

    def test_float_content_rejected(self):
        with pytest.raises(PathSyntaxError):
            parse_path("a[1.5]", "r1")

    def test_whitespace_in_bracket_rejected(self):
        with pytest.raises(PathSyntaxError, match="must be an integer or '\\*'"):
            parse_path("a[ 0 ]", "r1")

    def test_stray_closing_bracket_rejected(self):
        with pytest.raises(PathSyntaxError, match="unexpected ']'"):
            parse_path("a]b.c", "r1")

    def test_trailing_content_after_bracket_rejected(self):
        with pytest.raises(PathSyntaxError, match="after ']'"):
            parse_path("a[0]b", "r1")

    def test_nested_bracket_rejected(self):
        with pytest.raises(PathSyntaxError):
            parse_path("a[[0]", "r1")

    def test_empty_path_rejected(self):
        with pytest.raises(PathSyntaxError):
            parse_path("", "r1")

    def test_double_dot_rejected(self):
        with pytest.raises(PathSyntaxError, match="empty path segment"):
            parse_path("a..b", "r1")

    def test_trailing_dot_rejected(self):
        with pytest.raises(PathSyntaxError, match="empty path segment"):
            parse_path("a.b.", "r1")

    def test_error_names_rule_and_path(self):
        with pytest.raises(PathSyntaxError, match="Rule 'myrule'.*'bad\\[x\\]'"):
            parse_path("bad[x]", "myrule")

    def test_path_syntax_error_is_rule_validation_error(self):
        from yaml_transformer.errors import RuleValidationError

        assert issubclass(PathSyntaxError, RuleValidationError)


class TestFormatLocation:
    def test_keys_only(self):
        assert format_location([Key("a"), Key("b")]) == "a.b"

    def test_index_after_key(self):
        assert format_location([Key("a"), Index(3), Key("b")]) == "a[3].b"

    def test_nested_indices(self):
        assert (
            format_location([Key("a"), Index(3), Key("b"), Index(1), Key("c")])
            == "a[3].b[1].c"
        )


class TestResolvePath:
    def test_top_level_field(self, data):
        assert values_of(resolve_path(data, "name", "r")) == ["top"]

    def test_nested_field(self, data):
        assert values_of(resolve_path(data, "metadata.labels.env", "r")) == ["dev"]

    def test_mapping_value(self, data):
        assert values_of(resolve_path(data, "metadata.labels", "r")) == [
            {"env": "dev"}
        ]

    def test_missing_key(self, data):
        with pytest.raises(PathResolutionError, match="does not exist"):
            resolve_path(data, "metadata.labels.missing", "r")

    def test_missing_top_level_key(self, data):
        with pytest.raises(PathResolutionError, match="missing key 'absent'"):
            resolve_path(data, "absent", "r")

    def test_missing_key_lists_available_keys(self, data):
        with pytest.raises(PathResolutionError, match="available keys: name, metadata"):
            resolve_path(data, "absent", "r")

    def test_traverses_non_mapping(self, data):
        with pytest.raises(PathResolutionError, match="not a mapping"):
            resolve_path(data, "name.child", "r")

    def test_missing_key_with_if_exists_is_skip(self, data):
        assert resolve_path(data, "absent", "r", if_exists=True) == []

    def test_index_resolution(self):
        doc = {"items": [{"name": "a"}, {"name": "b"}, {"name": "c"}]}
        assert values_of(resolve_path(doc, "items[1].name", "r")) == ["b"]

    def test_negative_index_resolution(self):
        doc = {"items": [{"name": "a"}, {"name": "b"}, {"name": "c"}]}
        assert values_of(resolve_path(doc, "items[-1].name", "r")) == ["c"]

    def test_index_out_of_range_fails(self):
        doc = {"items": [{"name": "a"}, {"name": "b"}]}
        with pytest.raises(PathResolutionError, match="out of range"):
            resolve_path(doc, "items[5].name", "r")

    def test_index_out_of_range_names_concrete_path(self):
        doc = {"spec": {"containers": [{"image": "x"}]}}
        with pytest.raises(PathResolutionError, match="spec.containers"):
            resolve_path(doc, "spec.containers[5].image", "r")

    def test_index_on_non_array_fails(self):
        doc = {"metadata": {"a": 1}}
        with pytest.raises(PathResolutionError, match="not an array"):
            resolve_path(doc, "metadata[0]", "r")

    def test_index_on_non_array_fails_even_with_if_exists(self):
        doc = {"metadata": {"a": 1}}
        with pytest.raises(PathResolutionError, match="not an array"):
            resolve_path(doc, "metadata[0]", "r", if_exists=True)

    def test_wildcard_over_scalars(self):
        doc = {"tags": ["dev", "test"]}
        result = resolve_path(doc, "tags[*]", "r")
        assert values_of(result) == ["dev", "test"]

    def test_wildcard_over_object_field(self):
        doc = {"containers": [{"image": "a"}, {"image": "b"}]}
        result = resolve_path(doc, "containers[*].image", "r")
        assert values_of(result) == ["a", "b"]

    def test_wildcard_on_empty_array_is_no_op(self):
        doc = {"tags": []}
        assert resolve_path(doc, "tags[*]", "r") == []

    def test_wildcard_on_non_array_fails(self):
        doc = {"containers": {"image": "a"}}
        with pytest.raises(PathResolutionError, match="not an array"):
            resolve_path(doc, "containers[*]", "r")

    def test_wildcard_on_non_array_fails_even_with_if_exists(self):
        doc = {"containers": "not-a-list"}
        with pytest.raises(PathResolutionError, match="not an array"):
            resolve_path(doc, "containers[*]", "r", if_exists=True)

    def test_key_walk_meets_list_fails_even_with_if_exists(self):
        doc = {"a": [[{"c": 1}]]}
        with pytest.raises(PathResolutionError, match="not a mapping"):
            resolve_path(doc, "a[*].b[*].c", "r", if_exists=True)

    def test_nested_wildcards_document_order(self):
        doc = {
            "a": [
                {"b": [{"c": 1}, {"c": 2}]},
                {"b": [{"c": 3}]},
            ]
        }
        result = resolve_path(doc, "a[*].b[*].c", "r")
        assert values_of(result) == [1, 2, 3]
        assert [format_location(loc) for loc, _ in result] == [
            "a[0].b[0].c",
            "a[0].b[1].c",
            "a[1].b[0].c",
        ]

    def test_missing_key_error_reports_concrete_path(self):
        doc = {"containers": [{"image": "a"}, {"image": "b"}, {"name": "c"}]}
        with pytest.raises(PathResolutionError, match="containers\\[2\\]"):
            resolve_path(doc, "containers[*].image", "r")

    def test_missing_key_error_reports_rule_name(self):
        doc = {"containers": [{"name": "c"}]}
        with pytest.raises(PathResolutionError, match="Rule 'img-rule'"):
            resolve_path(doc, "containers[*].image", "img-rule")

    def test_if_exists_skips_missing_branches(self):
        doc = {
            "a": [
                {"b": [{"c": 1}]},
                {"name": "no-b"},
                {"b": [{"name": "no-c"}]},
            ]
        }
        result = resolve_path(doc, "a[*].b[*].c", "r", if_exists=True)
        assert values_of(result) == [1]

    def test_if_exists_skips_out_of_range_index(self):
        doc = {"items": [{"name": "a"}]}
        assert resolve_path(doc, "items[3]", "r", if_exists=True) == []


class TestSetPath:
    def test_set_top_level(self, data):
        location, _ = resolve_path(data, "name", "r")[0]
        set_path(data, location, "changed")
        assert data["name"] == "changed"

    def test_set_nested(self, data):
        location, _ = resolve_path(data, "metadata.labels.env", "r")[0]
        set_path(data, location, "prod")
        assert data["metadata"]["labels"]["env"] == "prod"

    def test_set_through_index(self):
        doc = {"items": [{"name": "a"}, {"name": "b"}]}
        location, _ = resolve_path(doc, "items[1].name", "r")[0]
        set_path(data=doc, location=location, value="B")
        assert doc["items"][1]["name"] == "B"

    def test_set_through_wildcard_locations(self):
        doc = {"containers": [{"image": "a"}, {"image": "b"}]}
        for location, _ in resolve_path(doc, "containers[*].image", "r"):
            set_path(doc, location, "rewritten")
        assert doc["containers"] == [
            {"image": "rewritten"},
            {"image": "rewritten"},
        ]
