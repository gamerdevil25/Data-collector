from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.pipeline_service import PipelineService
from app.core.progress import ConsoleProgressReporter


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", required=True)
    args = parser.parse_args()
    print(
        json.dumps(
            PipelineService().ingest_topic(
                args.topic,
                use_seed_if_empty=True,
                progress=ConsoleProgressReporter(prefix="script"),
            ).__dict__,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
