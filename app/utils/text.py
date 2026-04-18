from __future__ import annotations

import re
from collections import Counter
from typing import Iterable


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9\s_-]", "", value)
    return re.sub(r"[\s_-]+", "-", value).strip("-")


def first_sentence(text: str, max_chars: int = 220) -> str:
    text = normalize_whitespace(text)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def has_enough_text(text: str, min_words: int = 80) -> bool:
    return len(text.split()) >= min_words


def merge_non_empty(parts: Iterable[str], sep: str = "\n\n") -> str:
    return sep.join(part.strip() for part in parts if part and part.strip())


def tokenize_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def sentence_count(text: str) -> int:
    return max(1, len(re.findall(r"[.!?]+", text)))


def unique_token_ratio(text: str) -> float:
    tokens = tokenize_words(text)
    if not tokens:
        return 0.0
    return len(set(tokens)) / len(tokens)


def repeated_token_ratio(text: str) -> float:
    tokens = tokenize_words(text)
    if len(tokens) < 2:
        return 0.0
    counts = Counter(tokens)
    repeated = sum(count - 1 for count in counts.values() if count > 1)
    return repeated / len(tokens)


def keyword_overlap_score(text: str, keywords: Iterable[str]) -> float:
    tokens = set(tokenize_words(text))
    keyword_tokens = set()
    for keyword in keywords:
        keyword_tokens.update(tokenize_words(keyword))
    if not keyword_tokens:
        return 0.0
    return len(tokens & keyword_tokens) / len(keyword_tokens)
