"""Integration tests invoking the CLI with sample input and rules files."""

import subprocess
import sys

import pytest
import yaml

INPUT = {
    "name": "my-service",
    "description": "old-service frontend",
    "status": "active",
    "tier": "free",
    "metadata": {"labels": {"env": "dev"}},
    "tags": ["dev", "test", "prod"],
    "containers": [
        {"name": "web", "image": "registry/web:1.0"},
        {"name": "api", "image": "registry/api:2.1"},
        {"name": "sidecar"},
    ],
    "pods": [
        {"containers": [{"image": "a"}, {"image": "b"}]},
        {"containers": [{"image": "c"}]},
    ],
}

RULES = [
    {
        "name": "swap-env",
        "target": "metadata.labels.env",
        "type": "substitute",
        "value": "prod",
    },
    {
        "name": "rename-service",
        "target": "description",
        "type": "regex_replace",
        "pattern": "old-service",
        "replacement": "new-service",
    },
    {
        "name": "upgrade-tier",
        "target": "tier",
        "type": "map",
        "mapping": {"free": "basic", "premium": "enterprise"},
    },
]

LEGACY_EXPECTED_OUTPUT = {
    "name": "my-service",
    "description": "new-service frontend",
    "status": "active",
    "tier": "basic",
    "metadata": {"labels": {"env": "prod"}},
    "tags": ["dev", "test", "prod"],
    "containers": [
        {"name": "web", "image": "registry/web:1.0"},
        {"name": "api", "image": "registry/api:2.1"},
        {"name": "sidecar"},
    ],
    "pods": [
        {"containers": [{"image": "a"}, {"image": "b"}]},
        {"containers": [{"image": "c"}]},
    ],
}


def run_cli(*argv):
    return subprocess.run(
        [sys.executable, "-m", "yaml_transformer", *argv],
        capture_output=True,
        text=True,
    )


def write_rules(tmp_path, rules_text):
    path = tmp_path / "rules.yaml"
    path.write_text(rules_text, encoding="utf-8")
    return path


@pytest.fixture
def input_file(tmp_path):
    path = tmp_path / "input.yaml"
    path.write_text(yaml.safe_dump(INPUT), encoding="utf-8")
    return path


@pytest.fixture
def rules_file(tmp_path):
    path = tmp_path / "rules.yaml"
    path.write_text(yaml.safe_dump(RULES), encoding="utf-8")
    return path


class TestBasicCli:
    def test_stdout_output_and_transformation(self, input_file, rules_file):
        result = run_cli(str(input_file), str(rules_file))
        assert result.returncode == 0, result.stderr
        output = yaml.safe_load(result.stdout)
        assert output["metadata"]["labels"]["env"] == "prod"
        assert output["description"] == "new-service frontend"
        assert output["tier"] == "basic"
        # Untouched fields are preserved.
        assert output["name"] == "my-service"
        assert output["status"] == "active"

    def test_output_file(self, input_file, rules_file, tmp_path):
        output_path = tmp_path / "out.yaml"
        result = run_cli(str(input_file), str(rules_file), "--output", str(output_path))
        assert result.returncode == 0, result.stderr
        assert result.stdout == ""
        output = yaml.safe_load(output_path.read_text(encoding="utf-8"))
        assert output["metadata"]["labels"]["env"] == "prod"

    def test_missing_input_file_exits_non_zero(self, rules_file):
        result = run_cli("/nonexistent/input.yaml", str(rules_file))
        assert result.returncode != 0
        assert "input file not found" in result.stderr

    def test_missing_rules_file_exits_non_zero(self, input_file):
        result = run_cli(str(input_file), "/nonexistent/rules.yaml")
        assert result.returncode != 0
        assert "rules file not found" in result.stderr

    def test_invalid_rule_exits_non_zero(self, input_file, tmp_path):
        bad_rules = tmp_path / "bad.yaml"
        bad_rules.write_text("- name: bad\n  target: name\n  type: delete\n", encoding="utf-8")
        result = run_cli(str(input_file), str(bad_rules))
        assert result.returncode != 0
        assert "unsupported rule type" in result.stderr

    def test_unreachable_path_exits_non_zero(self, input_file, tmp_path):
        bad_rules = tmp_path / "bad.yaml"
        bad_rules.write_text(
            "- name: bad\n  target: no.such.path\n  type: substitute\n  value: x\n",
            encoding="utf-8",
        )
        result = run_cli(str(input_file), str(bad_rules))
        assert result.returncode != 0
        assert "does not exist" in result.stderr


class TestIndexTargetingCli:
    def test_index_targeting(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: pin\n"
            "  target: containers[0].image\n"
            "  type: substitute\n"
            "  value: registry/web:2.0\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        output = yaml.safe_load(result.stdout)
        assert output["containers"][0]["image"] == "registry/web:2.0"
        assert output["containers"][1]["image"] == "registry/api:2.1"

    def test_negative_index_targeting(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: last-tag\n"
            "  target: tags[-1]\n"
            "  type: substitute\n"
            "  value: staging\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        assert yaml.safe_load(result.stdout)["tags"] == ["dev", "test", "staging"]

    def test_out_of_range_index_fails_with_concrete_path(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: bad-idx\n"
            "  target: containers[5].image\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "bad-idx" in result.stderr
        assert "out of range" in result.stderr
        assert "containers" in result.stderr

    def test_index_on_mapping_fails_even_with_if_exists(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: bad\n"
            "  target: metadata[0]\n"
            "  type: substitute\n"
            "  value: x\n"
            "  if_exists: true\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "not an array" in result.stderr


class TestWildcardTargetingCli:
    def test_wildcard_regex_replace_over_object_field(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: retag\n"
            "  target: containers[*].image\n"
            "  type: regex_replace\n"
            "  pattern: registry\n"
            "  replacement: mirror\n"
            "  if_exists: true\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        output = yaml.safe_load(result.stdout)
        assert output["containers"][0]["image"] == "mirror/web:1.0"
        assert output["containers"][1]["image"] == "mirror/api:2.1"
        assert "image" not in output["containers"][2]

    def test_map_over_scalar_array(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: retag\n"
            "  target: tags[*]\n"
            "  type: map\n"
            "  mapping:\n"
            "    dev: prod\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        assert yaml.safe_load(result.stdout)["tags"] == ["prod", "test", "prod"]

    def test_substitute_over_scalar_array(self, tmp_path):
        doc = tmp_path / "input.yaml"
        doc.write_text("tags:\n  - dev\n  - test\n", encoding="utf-8")
        rules = write_rules(
            tmp_path,
            "- name: all\n"
            "  target: tags[*]\n"
            "  type: substitute\n"
            "  value: prod\n",
        )
        result = run_cli(str(doc), str(rules))
        assert result.returncode == 0, result.stderr
        assert yaml.safe_load(result.stdout)["tags"] == ["prod", "prod"]

    def test_nested_wildcard_targeting(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: pods\n"
            "  target: pods[*].containers[*].image\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        output = yaml.safe_load(result.stdout)
        assert output["pods"][0]["containers"] == [{"image": "x"}, {"image": "x"}]
        assert output["pods"][1]["containers"] == [{"image": "x"}]

    def test_nested_wildcards_apply_in_document_order(self, tmp_path):
        doc = tmp_path / "input.yaml"
        doc.write_text(
            "a:\n"
            "  - b:\n"
            "      - c: 1\n"
            "      - c: 2\n"
            "  - b:\n"
            "      - c: 3\n",
            encoding="utf-8",
        )
        rules = write_rules(
            tmp_path,
            "- name: order\n"
            "  target: a[*].b[*].c\n"
            "  type: map\n"
            "  mapping:\n"
            "    1: one\n"
            "    2: two\n"
            "    3: three\n",
        )
        result = run_cli(str(doc), str(rules))
        assert result.returncode == 0, result.stderr
        output = yaml.safe_load(result.stdout)
        assert [
            output["a"][i]["b"][j]["c"]
            for i in (0, 1)
            for j in range(len(output["a"][i]["b"]))
        ] == ["one", "two", "three"]

    def test_wildcard_on_empty_array_is_noop(self, tmp_path):
        doc = tmp_path / "input.yaml"
        doc.write_text("tags: []\n", encoding="utf-8")
        rules = write_rules(
            tmp_path,
            "- name: m\n"
            "  target: tags[*]\n"
            "  type: map\n"
            "  mapping:\n"
            "    dev: prod\n",
        )
        result = run_cli(str(doc), str(rules))
        assert result.returncode == 0, result.stderr
        assert yaml.safe_load(result.stdout) == {"tags": []}

    def test_wildcard_on_non_array_fails_even_with_if_exists(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: bad-type\n"
            "  target: metadata[*]\n"
            "  type: substitute\n"
            "  value: x\n"
            "  if_exists: true\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "not an array" in result.stderr

    def test_regex_replace_on_non_string_element_fails_with_concrete_path(
        self, tmp_path
    ):
        doc = tmp_path / "input.yaml"
        doc.write_text(
            "containers:\n"
            "  - image: a\n"
            "  - image: 42\n",
            encoding="utf-8",
        )
        rules = write_rules(
            tmp_path,
            "- name: re\n"
            "  target: containers[*].image\n"
            "  type: regex_replace\n"
            "  pattern: a\n"
            "  replacement: b\n"
            "  if_exists: true\n",
        )
        result = run_cli(str(doc), str(rules))
        assert result.returncode != 0
        assert "regex_replace can only be applied to string values" in result.stderr
        assert "containers[1].image" in result.stderr

    def test_later_rule_sees_earlier_wildcard_writes(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: one\n"
            "  target: tags[*]\n"
            "  type: substitute\n"
            "  value: premium\n"
            "- name: two\n"
            "  target: tags[*]\n"
            "  type: map\n"
            "  mapping:\n"
            "    premium: enterprise\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        assert yaml.safe_load(result.stdout)["tags"] == [
            "enterprise",
            "enterprise",
            "enterprise",
        ]


class TestIfExistsCli:
    def test_missing_element_fails_with_concrete_path(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: strict-img\n"
            "  target: containers[*].image\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "strict-img" in result.stderr
        assert "containers[2]" in result.stderr
        assert "missing key 'image'" in result.stderr
        assert "available keys: name" in result.stderr

    def test_if_exists_skips_missing_elements(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: maybe\n"
            "  target: containers[*].image\n"
            "  type: substitute\n"
            "  value: rewritten\n"
            "  if_exists: true\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        output = yaml.safe_load(result.stdout)
        assert output["containers"][0]["image"] == "rewritten"
        assert output["containers"][1]["image"] == "rewritten"
        assert output["containers"][2] == {"name": "sidecar"}

    def test_if_exists_at_multiple_depths(self, tmp_path):
        doc = tmp_path / "input.yaml"
        doc.write_text(
            "pods:\n"
            "  - containers:\n"
            "      - image: a\n"
            "  - name: bare\n"
            "  - containers:\n"
            "      - name: no-image\n",
            encoding="utf-8",
        )
        rules = write_rules(
            tmp_path,
            "- name: deep\n"
            "  target: pods[*].containers[*].image\n"
            "  type: substitute\n"
            "  value: x\n"
            "  if_exists: true\n",
        )
        result = run_cli(str(doc), str(rules))
        assert result.returncode == 0, result.stderr
        output = yaml.safe_load(result.stdout)
        assert output["pods"][0]["containers"][0]["image"] == "x"
        assert output["pods"][1] == {"name": "bare"}
        assert "image" not in output["pods"][2]["containers"][0]

    def test_if_exists_missing_top_level_key_is_noop(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: absent\n"
            "  target: absent.field\n"
            "  type: substitute\n"
            "  value: x\n"
            "  if_exists: true\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        assert "absent" not in yaml.safe_load(result.stdout)


class TestPathGrammarCli:
    def test_bracket_in_key_position_rejected(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: weird\n"
            "  target: weird[key].field\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "weird" in result.stderr
        assert "weird[key].field" in result.stderr

    def test_bracket_after_dot_rejected(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: bad-path\n"
            "  target: containers.[0].image\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "bad-path" in result.stderr
        assert "containers.[0].image" in result.stderr

    def test_unclosed_bracket_rejected(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: unclosed\n"
            "  target: containers[0.image\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "unclosed" in result.stderr

    def test_non_integer_bracket_content_rejected(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: content\n"
            "  target: tags[x]\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "must be an integer or '*'" in result.stderr

    def test_non_boolean_if_exists_rejected(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: bad-flag\n"
            "  target: name\n"
            "  type: substitute\n"
            "  value: x\n"
            "  if_exists: yes-please\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode != 0
        assert "'if_exists' must be a boolean" in result.stderr


class TestLegacyCompatibility:
    """Legacy mapping-only rules files behave exactly as before the change."""

    def test_legacy_output_identical(self, input_file, rules_file):
        result = run_cli(str(input_file), str(rules_file))
        assert result.returncode == 0, result.stderr
        assert yaml.safe_load(result.stdout) == LEGACY_EXPECTED_OUTPUT

    def test_legacy_missing_path_error_unchanged(self, input_file, tmp_path):
        bad_rules = write_rules(
            tmp_path,
            "- name: bad\n"
            "  target: metadata.labels.absent\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(bad_rules))
        assert result.returncode != 0
        assert "does not exist" in result.stderr
        assert "missing key 'absent'" in result.stderr

    def test_legacy_non_mapping_walk_error_unchanged(self, input_file, tmp_path):
        bad_rules = write_rules(
            tmp_path,
            "- name: bad\n"
            "  target: name.field\n"
            "  type: substitute\n"
            "  value: x\n",
        )
        result = run_cli(str(input_file), str(bad_rules))
        assert result.returncode != 0
        assert "is not a mapping" in result.stderr

    def test_legacy_non_string_regex_error_unchanged(self, tmp_path):
        bad_input = tmp_path / "input.yaml"
        bad_input.write_text("name: 42\n", encoding="utf-8")
        bad_rules = write_rules(
            tmp_path,
            "- name: bad\n"
            "  target: name\n"
            "  type: regex_replace\n"
            "  pattern: a\n"
            "  replacement: b\n",
        )
        result = run_cli(str(bad_input), str(bad_rules))
        assert result.returncode != 0
        assert "regex_replace can only be applied to string values" in result.stderr

    def test_legacy_sequential_rules_unchanged(self, input_file, tmp_path):
        rules = write_rules(
            tmp_path,
            "- name: one\n"
            "  target: tier\n"
            "  type: substitute\n"
            "  value: premium\n"
            "- name: two\n"
            "  target: tier\n"
            "  type: map\n"
            "  mapping:\n"
            "    premium: enterprise\n",
        )
        result = run_cli(str(input_file), str(rules))
        assert result.returncode == 0, result.stderr
        assert yaml.safe_load(result.stdout)["tier"] == "enterprise"
