from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import settings
from app.core.progress import ConsoleProgressReporter
from app.services.pipeline_service import PipelineService


def _seed_payload():
    timestamp = datetime.now(timezone.utc).isoformat()
    return [
        {
            "title": "Python Basics and Syntax",
            "url": "https://example.local/python-basics",
            "source": "seed",
            "content": "Python is a high-level programming language known for readability and a large ecosystem. Variables are dynamically typed, code blocks are defined by indentation, and the standard library covers text processing, web development, automation, and data science. Beginners often start with variables, conditionals, loops, functions, and modules. Tutorials usually explain data structures like lists, dictionaries, tuples, and sets before moving into object-oriented programming. Python is also popular for scripting, APIs, machine learning, and testing.",
            "topic": "python programming",
            "subtopic": "basics",
            "fetched_at": timestamp,
        },
        {
            "title": "Python Decorators Explained",
            "url": "https://example.local/python-decorators",
            "source": "seed",
            "content": "Decorators let Python developers wrap a function with additional behavior without modifying the original implementation directly. A decorator is usually a function that takes another function and returns a new callable. Common examples include logging, authorization, caching, and timing. The @syntax is shorthand for passing a function into a decorator. Understanding closures helps because decorators often capture arguments from the outer scope.",
            "topic": "python programming",
            "subtopic": "intermediate",
            "fetched_at": timestamp,
        },
        {
            "title": "Python Lists and Comprehensions",
            "url": "https://example.local/python-lists",
            "source": "seed",
            "content": "Lists are ordered, mutable sequences in Python. They can store mixed types, though consistent types are usually easier to reason about. List comprehensions provide a concise way to transform or filter items from an iterable into a new list. A typical comprehension has an expression, a loop, and an optional condition. Developers use them when they improve readability and avoid them when the expression becomes too complex.",
            "topic": "python programming",
            "subtopic": "data_structures",
            "fetched_at": timestamp,
        },
    ]


def seed_example_data():
    settings.raw_dir.mkdir(parents=True, exist_ok=True)
    seed_path = settings.raw_dir / "seed_python_programming.json"
    seed_path.write_text(json.dumps(_seed_payload(), indent=2), encoding="utf-8")
    progress = ConsoleProgressReporter(prefix="seed")
    result = PipelineService().ingest_topic("Python programming", use_seed_if_empty=True, progress=progress)
    return {"seed_path": str(seed_path), "result": result.__dict__}


if __name__ == "__main__":
    print(json.dumps(seed_example_data(), indent=2))
