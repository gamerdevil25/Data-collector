# Intelligent Data Collector for AI Model Training

Local-first Python project that collects topic-focused public content, cleans it, stores readable and machine-readable datasets, builds embeddings, saves vectors, and enables semantic search through a CLI, FastAPI backend, and React dashboard.

## Features

- Topic normalization and keyword generation
- Real API-first collection with scraping fallback only where appropriate
- Source catalog for active, planned, and token-required data sources
- HTML cleaning, deduplication, quality scoring, and source ranking
- Category-based Markdown storage
- Dataset-type materialization for Markdown, tables, JSON, text, media manifests, time-series, and graph files
- Chunking with metadata enrichment
- Embeddings with `sentence-transformers` and deterministic fallback
- Vector indexing with FAISS and NumPy fallback
- CLI commands for collection, indexing, search, and seeding
- FastAPI endpoints for ingest, search, chat, admin, and source discovery
- React dashboard for ingestion, search, chat, source catalog, and corpus inspection

## Quick Start

```bash
pip install -r requirements.txt
python scripts/seed_example_data.py
python -m app.cli.commands search --query "What are Python decorators?"
uvicorn app.api.server:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

## CLI Commands

```bash
python -m app.cli.commands collect --topic "Python programming"
python -m app.cli.commands collect --topic "Climate change" --data-type structured_tables --data-type semi_structured --data-type graph --data-type image
python -m app.cli.commands index --topic "Python programming"
python -m app.cli.commands search --query "list comprehensions"
python -m app.cli.commands seed
```

## Supported Dataset Types

- `markdown`
- `structured_tables`
- `semi_structured`
- `unstructured`
- `text`
- `image`
- `audio`
- `video`
- `time_series`
- `graph`

You can select one dataset type or multiple dataset types in the same ingestion run.

## Real Data Source Pipelines

The collector now uses a source registry and real API-backed collectors. The design is API-first, scraper-second, and batch/offline only for very large corpora.

### Active no-key collectors

| Source | Dataset types | What it collects |
| --- | --- | --- |
| OpenAlex | `markdown`, `text`, `semi_structured`, `structured_tables`, `graph` | Scholarly works, abstracts, authors, topics, citation metadata, related-work graph fields |
| Crossref | `markdown`, `text`, `semi_structured`, `structured_tables` | DOI metadata, titles, abstracts when available, publishers, licenses, subjects |
| Data.gov Catalog | `structured_tables`, `semi_structured`, `time_series`, `graph`, `text` | Government dataset metadata through the current `/search` API and resource/download URLs |
| Wikidata | `graph`, `semi_structured`, `structured_tables`, `text` | Entity descriptions, aliases, Wikidata IDs, concept links |
| Openverse | `image`, `audio`, `semi_structured` | Openly licensed image/audio metadata and media URLs |
| Wikipedia | `markdown`, `text`, `semi_structured`, `unstructured` | Encyclopedic topic text |
| Wikimedia Commons | `image`, `audio`, `video`, `semi_structured` | Free-use media metadata manifests |
| Stack Exchange | `markdown`, `text`, `semi_structured` | Practical technical Q&A content |

### Planned/token or batch sources

| Source | Status | Notes |
| --- | --- | --- |
| Europe PMC | Planned no-key collector | Life-sciences literature, open-access full text links, citations, annotations |
| PubMed / NCBI E-utilities | Planned no-key collector | Biomedical abstracts, citations, MeSH terms, PMC links |
| Common Crawl | Batch pipeline needed | Very large web corpus through CDX/WARC; should run as offline jobs |
| World Bank Indicators | Planned no-key collector | Country/economy time-series indicators |
| NOAA Climate Data Online | Requires free token | Climate observations and station data |
| NASA Open Data / OSDR | Mixed access | Catalog and archive-specific APIs; some endpoints require API keys |
| DBpedia | Planned SPARQL collector | Linked-data graph extracted from Wikipedia with fair-use limits |

## API Endpoints

- `GET /health`
- `GET /health/ready`
- `POST /ingest/topic`
- `POST /search/query`
- `POST /search/answer`
- `POST /chat/answer`
- `GET /sources/catalog`
- `GET /admin/stats`
- `GET /admin/topics`
- `GET /admin/indices/{topic}`

Source catalog examples:

```bash
curl http://127.0.0.1:8000/sources/catalog
curl "http://127.0.0.1:8000/sources/catalog?dataset_type=graph&active_only=true"
```

Example ingest payload with multiple dataset types:

```json
{
  "topic": "Climate change",
  "use_seed_if_empty": true,
  "dataset_types": ["structured_tables", "semi_structured", "graph", "image"]
}
```

Example ingest response shape:

```json
{
  "topic": "climate change",
  "collected_documents": 22,
  "markdown_files": [],
  "chunks": 86,
  "index_name": "climate-change.faiss",
  "dataset_types": ["structured_tables", "semi_structured", "graph", "image"],
  "generated_artifacts": {
    "structured_tables": [".../documents.csv", ".../chunks.csv"],
    "semi_structured": [".../documents.json", ".../chunks.json"],
    "graph": [".../nodes.json", ".../edges.json"],
    "image": [".../image_manifest.json"]
  }
}
```

## Ethics and Safety

- Public and open sources only
- Prefer APIs and official catalogs over scraping
- Respect robots.txt where scraping is used
- Keep source/license metadata attached to collected records
- Verify media licenses before redistribution
- Use batch pipelines for very large sources like Common Crawl instead of interactive scraping
