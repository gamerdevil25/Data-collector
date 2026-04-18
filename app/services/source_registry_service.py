from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class SourceDefinition:
    key: str
    name: str
    url: str
    access: str
    data_types: List[str]
    collector: str | None
    notes: str
    priority: int = 50
    requires_key: bool = False
    license_note: str = "Verify source/license metadata before redistribution."
    docs_url: str | None = None
    status: str = "active"


class SourceRegistryService:
    def __init__(self) -> None:
        self.sources = self._build_sources()

    def list_sources(self, dataset_type: str | None = None, active_only: bool = False) -> List[SourceDefinition]:
        items = list(self.sources.values())
        if dataset_type:
            items = [item for item in items if dataset_type in item.data_types]
        if active_only:
            items = [item for item in items if item.collector]
        return sorted(items, key=lambda item: (item.requires_key, -item.priority, item.name))

    def grouped_by_type(self) -> Dict[str, List[SourceDefinition]]:
        grouped: Dict[str, List[SourceDefinition]] = {}
        for source in self.list_sources():
            for data_type in source.data_types:
                grouped.setdefault(data_type, []).append(source)
        return {key: sorted(value, key=lambda item: (item.requires_key, -item.priority, item.name)) for key, value in sorted(grouped.items())}

    def _build_sources(self) -> Dict[str, SourceDefinition]:
        sources = [
            SourceDefinition(
                key="openalex",
                name="OpenAlex",
                url="https://api.openalex.org/works",
                docs_url="https://developers.openalex.org/api-entities/works/search-works",
                access="REST API",
                data_types=["markdown", "text", "semi_structured", "structured_tables", "graph"],
                collector="OpenAlexCollector",
                priority=96,
                notes="Scholarly works, abstracts, citations, topics, authors, institutions, and graph relationships.",
            ),
            SourceDefinition(
                key="crossref",
                name="Crossref",
                url="https://api.crossref.org/works",
                docs_url="https://www.crossref.org/documentation/retrieve-metadata/rest-api/",
                access="REST API",
                data_types=["markdown", "text", "semi_structured", "structured_tables"],
                collector="CrossrefCollector",
                priority=91,
                notes="Bibliographic metadata, abstracts when available, licenses, funders, journals, and DOI records.",
            ),
            SourceDefinition(
                key="datagov",
                name="Data.gov Catalog",
                url="https://catalog.data.gov/search",
                docs_url="https://resources.data.gov/catalog-api/",
                access="Catalog API",
                data_types=["structured_tables", "semi_structured", "time_series", "graph", "text"],
                collector="DataGovCatalogCollector",
                priority=88,
                notes="US government dataset metadata and resource URLs. Actual data is usually linked from catalog records.",
            ),
            SourceDefinition(
                key="wikidata",
                name="Wikidata",
                url="https://www.wikidata.org/w/api.php",
                docs_url="https://www.wikidata.org/wiki/Wikidata:SPARQL_query_service",
                access="Wikibase API / SPARQL",
                data_types=["graph", "semi_structured", "structured_tables", "text"],
                collector="WikidataGraphCollector",
                priority=88,
                notes="Entity graph, descriptions, aliases, identifiers, and relationships around a topic.",
            ),
            SourceDefinition(
                key="openverse",
                name="Openverse",
                url="https://api.openverse.engineering/v1/",
                docs_url="https://docs.openverse.org/api/reference/made_with_ov.html",
                access="REST API",
                data_types=["image", "audio", "semi_structured"],
                collector="OpenverseMediaCollector",
                priority=84,
                notes="Openly licensed image and audio metadata. License details should still be verified per item.",
            ),
            SourceDefinition(
                key="wikipedia",
                name="Wikipedia",
                url="https://en.wikipedia.org/w/api.php",
                access="MediaWiki API",
                data_types=["markdown", "text", "semi_structured", "unstructured"],
                collector="WikipediaApiCollector",
                priority=82,
                notes="Broad encyclopedic text summaries and topic overviews.",
            ),
            SourceDefinition(
                key="wikimedia_commons",
                name="Wikimedia Commons",
                url="https://commons.wikimedia.org/w/api.php",
                docs_url="https://commons.wikimedia.org/wiki/Commons:API",
                access="MediaWiki API",
                data_types=["image", "audio", "video", "semi_structured"],
                collector="WikimediaMediaCollector",
                priority=82,
                notes="Free-use media files and file metadata from Wikimedia Commons.",
            ),
            SourceDefinition(
                key="stackexchange",
                name="Stack Exchange",
                url="https://api.stackexchange.com/2.3/search/advanced",
                access="REST API",
                data_types=["markdown", "text", "semi_structured"],
                collector="StackExchangeApiCollector",
                priority=78,
                notes="Technical Q&A content useful for tutorials and practical examples.",
            ),
            SourceDefinition(
                key="europepmc",
                name="Europe PMC",
                url="https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                docs_url="https://europepmc.org/RestfulWebService",
                access="REST API",
                data_types=["markdown", "text", "semi_structured", "structured_tables", "graph"],
                collector=None,
                priority=86,
                notes="Life-sciences literature, open-access full text links, references, citations, annotations.",
            ),
            SourceDefinition(
                key="pubmed",
                name="NCBI PubMed / E-utilities",
                url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/",
                docs_url="https://www.ncbi.nlm.nih.gov/home/develop/api/",
                access="REST API",
                data_types=["markdown", "text", "semi_structured", "structured_tables"],
                collector=None,
                priority=84,
                notes="Biomedical citations, abstracts, MeSH terms, and links to PubMed Central where available.",
            ),
            SourceDefinition(
                key="common_crawl",
                name="Common Crawl",
                url="https://index.commoncrawl.org/",
                docs_url="https://index.commoncrawl.org/",
                access="CDX index / WARC files",
                data_types=["unstructured", "text", "markdown", "semi_structured"],
                collector=None,
                priority=76,
                notes="Massive open web crawl corpus. Best for batch/offline pipelines, not interactive ingestion.",
            ),
            SourceDefinition(
                key="world_bank",
                name="World Bank Indicators",
                url="https://api.worldbank.org/v2/",
                docs_url="https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation",
                access="REST API",
                data_types=["time_series", "structured_tables", "semi_structured"],
                collector=None,
                priority=80,
                notes="Nearly 16,000 country/economy time-series indicators across development datasets.",
            ),
            SourceDefinition(
                key="noaa_cdo",
                name="NOAA Climate Data Online",
                url="https://www.ncei.noaa.gov/cdo-web/api/v2/",
                docs_url="https://www.ncei.noaa.gov/cdo-web/webservices/v2",
                access="REST API",
                data_types=["time_series", "structured_tables", "semi_structured"],
                collector=None,
                priority=78,
                requires_key=True,
                notes="Weather and climate observations. Requires a free NOAA token.",
            ),
            SourceDefinition(
                key="nasa_open_data",
                name="NASA Open Data / OSDR",
                url="https://data.nasa.gov/",
                docs_url="https://www.nasa.gov/reference/osdr-developer-api",
                access="Catalog and REST APIs",
                data_types=["structured_tables", "semi_structured", "time_series", "image", "video"],
                collector=None,
                priority=76,
                notes="NASA dataset catalog and domain archives; some APIs require keys or archive-specific access patterns.",
            ),
            SourceDefinition(
                key="dbpedia",
                name="DBpedia",
                url="https://dbpedia.org/sparql",
                docs_url="https://www.dbpedia.org/resources/sparql/",
                access="SPARQL endpoint",
                data_types=["graph", "structured_tables", "semi_structured"],
                collector=None,
                priority=74,
                notes="Linked-data graph extracted from Wikipedia with public SPARQL endpoint and fair-use limits.",
            ),
        ]
        return {source.key: source for source in sources}
