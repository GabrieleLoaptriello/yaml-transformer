"""Error types shared across the transformer modules."""


class TransformerError(Exception):
    """Base class for user-facing transformer errors."""


class FileLoadError(TransformerError):
    """A required file is missing or cannot be parsed."""


class RuleValidationError(TransformerError):
    """The rules file contains an invalid rule."""


class PathSyntaxError(RuleValidationError):
    """A rule target path violates the path grammar."""


class PathResolutionError(TransformerError):
    """A rule targets a path that does not exist in the input YAML."""
