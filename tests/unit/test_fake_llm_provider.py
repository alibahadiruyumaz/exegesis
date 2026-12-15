"""The in-memory ``LLMProvider`` fake honours the port."""

import pytest
from fake_llm_provider import FakeLLMProvider

from exegesis.generation.ports import LLMError, LLMProvider, LLMRequest

REQUEST = LLMRequest(system="rules", user="question")


def test_returns_the_replies_in_order() -> None:
    provider: LLMProvider = FakeLLMProvider(["first", "second"])

    assert provider.complete(REQUEST) == "first"
    assert provider.complete(REQUEST) == "second"


def test_raises_llm_error_when_no_reply_is_left() -> None:
    provider = FakeLLMProvider(["only"])
    provider.complete(REQUEST)

    with pytest.raises(LLMError):
        provider.complete(REQUEST)


def test_raises_llm_error_when_it_was_given_no_replies() -> None:
    with pytest.raises(LLMError):
        FakeLLMProvider([]).complete(REQUEST)
