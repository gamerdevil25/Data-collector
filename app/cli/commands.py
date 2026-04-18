from __future__ import annotations

import argparse
import json

from app.core.config import settings
from app.core.progress import ConsoleProgressReporter
from app.domain.data_types import SUPPORTED_DATA_TYPES
from app.services.embedding_service import EmbeddingService
from app.services.pipeline_service import PipelineService
from app.services.search_service import SearchService
from app.services.vector_store_service import VectorStoreService
from app.storage.metadata_store import MetadataStore



def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Intelligent Data Collector CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    collect_parser = subparsers.add_parser("collect", help="Collect, clean, store, and index a topic")
    collect_parser.add_argument("--topic", required=True)
    collect_parser.add_argument("--data-type", dest="dataset_types", action="append", choices=SUPPORTED_DATA_TYPES, help="Select one or more dataset types")

    index_parser = subparsers.add_parser("index", help="Re-index an existing topic from raw storage")
    index_parser.add_argument("--topic", required=True)

    search_parser = subparsers.add_parser("search", help="Search indexed chunks")
    search_parser.add_argument("--query", required=True)
    search_parser.add_argument("--topic", required=False)
    search_parser.add_argument("--top-k", type=int, default=settings.default_top_k)

    subparsers.add_parser("seed", help="Seed example data")
    return parser



def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    pipeline = PipelineService()
    progress = ConsoleProgressReporter(prefix="cli")

    if args.command == "collect":
        print(json.dumps(pipeline.ingest_topic(args.topic, use_seed_if_empty=True, progress=progress, dataset_types=args.dataset_types).__dict__, indent=2))
        return

    if args.command == "index":
        print(json.dumps(pipeline.index_existing_topic(args.topic, progress=progress).__dict__, indent=2))
        return

    if args.command == "search":
        service = SearchService(
            embedding_service=EmbeddingService(settings.embedding_model),
            vector_store_service=VectorStoreService(settings.indices_dir, MetadataStore(settings.processed_dir)),
        )
        results = service.search(args.query, topic=args.topic, top_k=args.top_k)
        print(json.dumps([result.__dict__ for result in results], indent=2))
        return

    if args.command == "seed":
        from scripts.seed_example_data import seed_example_data
        print(json.dumps(seed_example_data(), indent=2))


if __name__ == "__main__":
    main()
