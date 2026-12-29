"""AI chaqiruvsiz testlar: LLM o'rniga soxta obyektlar ishlatiladi."""
from types import SimpleNamespace

import pytest
from openai import OpenAIError

import main
from developer import Developer
from llm import LLM, LLMError
from reviewer import Reviewer, parse_review, syntax_errors

GOOD = "```python\nprint('salom')\n```"
BAD = "```python\ndef f(:\n```"


class FakeLLM:
    """Javoblarni navbat bilan qaytaradi; istisno berilsa, uni ko'taradi."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def ask(self, system, messages, temperature=0.3):
        self.calls.append((system, messages))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def run(llm):
    return main.run("vazifa", Developer(llm), Reviewer(llm))


def test_approved_at_once():
    llm = FakeLLM(GOOD, "OK")
    result = run(llm)
    assert result.review.approved and result.fixes == 0
    assert len(llm.calls) == 2


def test_fix_receives_feedback():
    llm = FakeLLM(GOOD, "XATO\n1. import yo'q", GOOD, "OK")
    result = run(llm)
    assert result.review.approved and result.fixes == 1
    assert "import yo'q" in llm.calls[2][1][-1]["content"]


def test_stops_after_two_fixes():
    llm = FakeLLM(GOOD, "XATO 1", GOOD, "XATO 2", GOOD, "XATO 3")
    result = run(llm)
    assert not result.review.approved and result.fixes == main.MAX_FIXES == 2
    assert not llm.answers
    assert "XATO 3" in main.format_result(result)


def test_syntax_error_returned_without_ai_review():
    llm = FakeLLM(BAD, GOOD, "OK")
    result = run(llm)
    assert result.fixes == 1 and len(llm.calls) == 3
    assert "sintaksis" in llm.calls[1][1][-1]["content"]


def test_code_kept_when_review_fails():
    result = run(FakeLLM(GOOD, LLMError("limit")))
    assert result.answer == GOOD and not result.review.approved


def test_code_kept_when_fix_fails():
    result = run(FakeLLM(GOOD, "XATO", LLMError("limit")))
    assert result.answer == GOOD and result.fixes == 0


@pytest.mark.parametrize("text, approved", [
    ("OK", True), ("**OK**", True), ("ok.", True),
    ("XATO\n1. ...", False), ("OKAY emas", False), ("", False),
])
def test_parse_review(text, approved):
    assert parse_review(text).approved is approved


def test_syntax_errors():
    assert syntax_errors(GOOD) == []
    assert syntax_errors("1. Kod:\n   ```python\n   x = 1\n   ```") == []
    assert syntax_errors(BAD)
    assert syntax_errors("kod yo'q")
    assert syntax_errors("```python\nx = 1\n")  # yopilmagan (uzilib qolgan) blok


def fake_provider(name, reply):
    def create(**kwargs):
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=reply))])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return name, client, "model"


@pytest.mark.parametrize("first_reply", [OpenAIError("limit"), "", None])
def test_fallback_to_second_provider(first_reply):
    llm = LLM([fake_provider("groq", first_reply), fake_provider("gemini", "javob")])
    assert llm.ask("s", []) == "javob"


def test_all_providers_fail():
    llm = LLM([fake_provider("groq", OpenAIError("x")), fake_provider("gemini", "")])
    with pytest.raises(LLMError):
        llm.ask("s", [])


def test_no_keys():
    with pytest.raises(LLMError):
        LLM([])


def test_main_without_task():
    assert main.main([]) == 2
