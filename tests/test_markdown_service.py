from pathlib import Path

from app.domain.models import CollectedDocument
from app.services.markdown_service import MarkdownService


def test_markdown_written(tmp_path: Path):
    service = MarkdownService(tmp_path)
    document = CollectedDocument("Sample Title", "https://example.com", "seed", "content " * 50, "python", "basics")
    paths = service.save_documents([document], tmp_path)
    assert len(paths) == 1
    assert Path(paths[0]).exists()
    assert "# Sample Title" in Path(paths[0]).read_text(encoding="utf-8")
