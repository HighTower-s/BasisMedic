"""The daily gateway budget: cached answers are free, uncached ones are charged, and
the budget refuses rather than silently overspending."""

import json
from types import SimpleNamespace

import pytest

import app.llm as llm_module
from app.llm import RateLimitError, chat


def _fake_response(content="hello"):
    return SimpleNamespace(
        model_dump=lambda: {
            "choices": [{"message": {"role": "assistant", "content": content, "tool_calls": None}}]
        }
    )


class _FakeCompletions:
    def __init__(self, calls: list):
        self.calls = calls

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return _fake_response()


class _FakeClient:
    def __init__(self, completions):
        self.chat = SimpleNamespace(completions=completions)


@pytest.fixture
def client_and_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(llm_module.config, "CHAT_CACHE_DIR", tmp_path / "chat_cache")
    calls: list = []
    monkeypatch.setattr(llm_module, "_chat_client", lambda: _FakeClient(_FakeCompletions(calls)))
    return calls


def test_budget_refuses_once_spent(client_and_calls, monkeypatch):
    monkeypatch.setattr(llm_module.config, "daily_chat_limit", lambda: 2)

    chat([{"role": "user", "content": "a"}], model="m")
    chat([{"role": "user", "content": "b"}], model="m")
    with pytest.raises(RateLimitError):
        chat([{"role": "user", "content": "c"}], model="m")

    assert len(client_and_calls) == 2  # the refused call never reached the gateway


def test_cache_hit_is_not_charged(client_and_calls, monkeypatch):
    monkeypatch.setattr(llm_module.config, "daily_chat_limit", lambda: 1)

    messages = [{"role": "user", "content": "a"}]
    chat(messages, model="m")
    chat(messages, model="m")  # served from cache, so it must not need budget

    assert len(client_and_calls) == 1


def test_counter_resets_on_a_new_day(client_and_calls, monkeypatch):
    monkeypatch.setattr(llm_module.config, "daily_chat_limit", lambda: 1)
    chat([{"role": "user", "content": "a"}], model="m")

    stale = json.loads(llm_module.config.USAGE_PATH.read_text(encoding="utf-8"))
    stale["date"] = "2000-01-01"
    llm_module.config.USAGE_PATH.write_text(json.dumps(stale), encoding="utf-8")

    chat([{"role": "user", "content": "b"}], model="m")
    assert len(client_and_calls) == 2


def test_corrupt_usage_file_does_not_crash(client_and_calls, monkeypatch):
    monkeypatch.setattr(llm_module.config, "daily_chat_limit", lambda: 1)
    llm_module.config.USAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    llm_module.config.USAGE_PATH.write_text("not json", encoding="utf-8")

    chat([{"role": "user", "content": "a"}], model="m")
    assert len(client_and_calls) == 1
