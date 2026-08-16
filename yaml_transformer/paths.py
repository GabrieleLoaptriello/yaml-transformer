"""Target path tokenization, multi-match resolution, and location-aware writes.

Grammar (composable at any position):

- ``key``        — walk a mapping key
- ``key[n]``     — index into an array (negative indices allowed, Python
  semantics, ``[-1]`` is the last element)
- ``key[*]``     — wildcard matching every element of an array

Segments containing ``[`` in key position (e.g. ``weird[key]``), the form
``key.[n]`` (bracket after a dot), unclosed brackets, and non-integer
non-``*`` bracket content are rejected as syntax errors.
"""

import re
from dataclasses import dataclass

from yaml_transformer.errors import PathResolutionError, PathSyntaxError

_INTEGER_RE = re.compile(r"-?\d+")


@dataclass(frozen=True)
class Key:
    """A mapping key segment."""

    name: str


@dataclass(frozen=True)
class Index:
    """A concrete array index segment."""

    value: int


@dataclass(frozen=True)
class Wildcard:
    """An array wildcard segment matching every element."""


def parse_path(path, rule_name=None):
    """Tokenize ``path`` into a list of Key / Index / Wildcard segments.

    Raises PathSyntaxError (a RuleValidationError) for any malformed path,
    naming the rule and the offending path.
    """
    label = f"Rule '{rule_name}': " if rule_name else ""

    def err(message):
        return PathSyntaxError(f"{label}invalid target path '{path}': {message}")

    if not isinstance(path, str) or not path:
        raise err("target path must be a non-empty string")

    segments = []
    for part in path.split("."):
        _parse_part(part, segments, err)
    return segments


def _parse_part(part, segments, err):
    start = part.find("[")
    if start == -1:
        if not part:
            raise err(
                "empty path segment (check for '..', or a leading/trailing '.')"
            )
        if "]" in part:
            raise err(f"unexpected ']' in segment '{part}'")
        segments.append(Key(part))
        return

    if start == 0:
        raise err(
            f"bracket in key position in segment '{part}' "
            f"(indexing binds to a preceding key, e.g. 'key[0]')"
        )
    key = part[:start]
    if "[" in key or "]" in key:
        raise err(f"unexpected bracket in segment '{part}'")
    close = part.find("]", start)
    if close == -1:
        raise err(f"unclosed '[' in segment '{part}'")
    content = part[start + 1 : close]
    trailing = part[close + 1 :]
    if trailing:
        raise err(f"unexpected content after ']' in segment '{part}'")
    if content == "*":
        segments.append(Key(key))
        segments.append(Wildcard())
    elif _INTEGER_RE.fullmatch(content):
        segments.append(Key(key))
        segments.append(Index(int(content)))
    else:
        raise err(
            f"bracket in key position in segment '{part}': bracket content "
            f"'{content}' must be an integer or '*' (brackets are reserved "
            f"for indexing, e.g. 'key[0]' or 'key[*]')"
        )


def format_location(location):
    """Render a concrete location (list of Key/Index) as ``a[3].b`` style."""
    parts = []
    for segment in location:
        if isinstance(segment, Key):
            parts.append(("." if parts else "") + segment.name)
        else:
            parts.append(f"[{segment.value}]")
    return "".join(parts)


def resolve_path(data, target, rule_name, if_exists=False):
    """Resolve ``target`` to an ordered list of ``(location, value)`` pairs.

    Paths without wildcards yield a singleton list; wildcards fan out to the
    cartesian set of concrete locations in document order, depth-first. A
    wildcard over an empty array yields an empty list.

    With ``if_exists=True``, branches that hit a missing key (or an
    out-of-range index) are skipped instead of raising. Type mismatches
    always raise PathResolutionError.
    """
    segments = parse_path(target, rule_name)
    matches = [([], data)]
    for segment in segments:
        expanded = []
        for concrete, value in matches:
            if isinstance(segment, Key):
                expanded.extend(
                    _walk_key(concrete, value, segment, target, rule_name, if_exists)
                )
            else:
                expanded.extend(
                    _walk_array(
                        concrete, value, segment, target, rule_name, if_exists
                    )
                )
        matches = expanded
    return matches


def _walk_key(concrete, value, segment, target, rule_name, if_exists):
    here = format_location(concrete) or "root"
    if not isinstance(value, dict):
        raise PathResolutionError(
            f"Rule '{rule_name}': cannot resolve target '{target}': "
            f"'{here}' is not a mapping (got {type(value).__name__}); "
            f"key '{segment.name}' cannot be resolved on it"
        )
    if segment.name not in value:
        if if_exists:
            return []
        available = ", ".join(str(k) for k in value) or "(none)"
        raise PathResolutionError(
            f"Rule '{rule_name}': target path '{target}' does not exist in "
            f"the input YAML (missing key '{segment.name}' at "
            f"'{format_location(concrete) or 'top level'}'; "
            f"available keys: {available})"
        )
    return [(concrete + [Key(segment.name)], value[segment.name])]


def _walk_array(concrete, value, segment, target, rule_name, if_exists):
    here = format_location(concrete) or "root"
    if not isinstance(value, list):
        raise PathResolutionError(
            f"Rule '{rule_name}': cannot resolve target '{target}': "
            f"'{here}' is not an array (got {type(value).__name__})"
        )
    if isinstance(segment, Index):
        if not -len(value) <= segment.value < len(value):
            if if_exists:
                return []
            raise PathResolutionError(
                f"Rule '{rule_name}': index {segment.value} out of range at "
                f"'{here}' (array has {len(value)} elements)"
            )
        indices = [segment.value]
    else:
        indices = range(len(value))
    return [
        (concrete + [Index(i)], value[i]) for i in indices
    ]


def set_path(data, location, value):
    """Overwrite the value at the concrete ``location`` (must already exist)."""
    parent = data
    for segment in location[:-1]:
        parent = _descend(parent, segment)
    last = location[-1]
    if isinstance(last, Key):
        parent[last.name] = value
    else:
        parent[last.value] = value


def _descend(parent, segment):
    if isinstance(segment, Key):
        return parent[segment.name]
    return parent[segment.value]
