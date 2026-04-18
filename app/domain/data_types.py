from __future__ import annotations

SUPPORTED_DATA_TYPES = [
    "markdown",
    "structured_tables",
    "semi_structured",
    "unstructured",
    "text",
    "image",
    "audio",
    "video",
    "time_series",
    "graph",
]

DEFAULT_DATA_TYPES = ["markdown", "text", "semi_structured"]
TEXTUAL_DATA_TYPES = {"markdown", "structured_tables", "semi_structured", "unstructured", "text", "time_series", "graph"}
MEDIA_DATA_TYPES = {"image", "audio", "video"}


def normalize_dataset_types(dataset_types: list[str] | None) -> list[str]:
    if not dataset_types:
        return DEFAULT_DATA_TYPES.copy()
    normalized = []
    for item in dataset_types:
        key = item.strip().lower().replace(" ", "_")
        if key in SUPPORTED_DATA_TYPES and key not in normalized:
            normalized.append(key)
    return normalized or DEFAULT_DATA_TYPES.copy()
