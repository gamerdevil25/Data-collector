from app.services.source_registry_service import SourceRegistryService


def test_source_registry_groups_active_sources_by_type():
    service = SourceRegistryService()
    graph_sources = service.list_sources(dataset_type="graph", active_only=True)
    keys = {source.key for source in graph_sources}
    assert "openalex" in keys
    assert "wikidata" in keys


def test_source_registry_contains_token_required_sources():
    service = SourceRegistryService()
    sources = service.list_sources(dataset_type="time_series")
    assert any(source.key == "noaa_cdo" and source.requires_key for source in sources)
