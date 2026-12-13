import sys
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from reviewer import CodeReviewAssistant


def test_missing_key_cannot_approve(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = CodeReviewAssistant().review_code("x = 1")
    assert result["llm_completed"] is False
    assert "APPROVE" not in result["verdict"]


def test_invalid_response_keeps_heuristics(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    reviewer = CodeReviewAssistant()
    reviewer.client = Mock()
    reviewer.client.messages.create.return_value.content = [Mock(text='{"unexpected":1}')]
    result = reviewer.review_code("def demo(x=[]): pass")
    assert result["llm_completed"] is False
    assert result["stats"]["critical"] > 0
