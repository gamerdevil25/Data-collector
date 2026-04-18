from app.services.topic_service import TopicService


def test_topic_normalization_and_keywords():
    service = TopicService()
    assert service.normalize(" Python Programming!! ") == "python programming"
    keywords = service.generate_keywords("Python Programming")
    assert "python programming tutorial" in keywords
