from datetime import date, timedelta

import pytest

from app.services.chat import InvalidQuestionError, answer_question
from tests.conftest import add_cost


def seed(db):
    today = date.today()
    for offset in range(1, 4):
        add_cost(db, "EC2", today - timedelta(days=offset), 10.0)
    db.commit()


def test_fallback_answer_without_ai(db):
    seed(db)

    answer = answer_question(db, "Why did my bill spike?", ai=None)

    assert answer.model == "fallback"
    assert "ANTHROPIC_API_KEY" in answer.answer
    assert "aws" in answer.answer  # includes the data summary


def test_ai_answer_includes_context(db):
    seed(db)
    captured = {}

    class FakeAI:
        model = "fake-model"

        def complete(self, system, user):
            captured["system"] = system
            captured["user"] = user
            return "Your EC2 spend rose."

    answer = answer_question(db, "Why did my bill spike?", ai=FakeAI())

    assert answer.answer == "Your EC2 spend rose."
    assert answer.model == "fake-model"
    assert "EC2" in captured["user"]  # billing context injected
    assert "Why did my bill spike?" in captured["user"]


def test_empty_question_rejected(db):
    with pytest.raises(InvalidQuestionError):
        answer_question(db, "   ", ai=None)


def test_overlong_question_rejected(db):
    with pytest.raises(InvalidQuestionError):
        answer_question(db, "x" * 2001, ai=None)


def test_no_data_fallback_mentions_missing_data(db):
    answer = answer_question(db, "What am I spending?", ai=None)
    assert "No cost data" in answer.answer
