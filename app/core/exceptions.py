class CollectorError(Exception):
    """Raised when a collector fails in a non-recoverable way."""


class StorageError(Exception):
    """Raised when persistence fails."""


class SearchIndexError(Exception):
    """Raised when indexing or search cannot be completed."""
