from app.domain.models import CollectedDocument
from app.services.cleaning_service import CleaningService


def test_cleaning_service_removes_noise():
    service = CleaningService()
    html = "<html><body><nav>menu</nav><h1>Title</h1><p>Useful content here for testing words repeated enough to pass threshold useful content here for testing words repeated enough to pass threshold.</p><script>alert(1)</script></body></html>"
    cleaned = service.clean_html(html)
    assert "menu" not in cleaned
    assert "Title" in cleaned


def test_deduplicate_documents():
    service = CleaningService()
    content = (
        "Python tutorials with clear explanations and concrete examples help learners understand functions, "
        "decorators, and data structures. This guide explains practical coding patterns, testing, and "
        "examples for beginners and intermediate developers."
    )
    documents = [
        CollectedDocument("A", "u1", "seed", content, "python"),
        CollectedDocument("B", "u2", "seed", content, "python"),
    ]
    cleaned = service.deduplicate(documents)
    assert len(cleaned) == 1


def test_cleaning_service_rejects_boilerplate_noise():
    service = CleaningService()
    noisy = CollectedDocument(
        "Spam",
        "https://example.com",
        "seed",
        "cookie subscribe sign in cookie subscribe sign in cookie subscribe sign in cookie subscribe sign in",
        "python",
    )
    assert service.clean_document(noisy) is None
