import json
from types import SimpleNamespace

import pytest

from advisor import config
from advisor.knowledge import GENERAL, detect_industry, hits, seed, words
from advisor.llm import LLMClient, extract_json


@pytest.mark.parametrize("text,key", [
    ("An app for students to learn maths with tutors", "edtech"), ("Mobile payments and digital wallet for remittance", "fintech"),
    ("Clinic booking for patients and doctors", "healthtech"), ("Solar energy and carbon tracking", "cleantech"),
    ("Smart irrigation for farmers", "agritech"), ("Something completely vague", "general")])
def test_detect_industry(text, key):
    k, prof = detect_industry(text)
    assert k == key and (prof is GENERAL if key == "general" else prof["name"])


def test_seed_is_deterministic_and_bounded():
    assert seed("abc", 11) == seed("ABC", 11) and 0 <= seed("x", 5) < 5


def test_hits_counts_distinct_prefixes():
    assert hits(words("learning students"), ["learn", "student", "zzz"]) == 2


@pytest.mark.parametrize("raw", ['{"a": 1}', '```json\n{"a": 1}\n```', 'Sure! Here it is: {"a": 1} hope it helps'])
def test_extract_json_variants(raw):
    assert extract_json(raw) == {"a": 1}


@pytest.mark.parametrize("raw", ["", "no json here", "[1, 2]"])
def test_extract_json_rejects(raw):
    with pytest.raises(ValueError):
        extract_json(raw)


def test_client_without_key_is_unavailable_and_raises():
    c = LLMClient(api_key="")
    assert not c.available
    with pytest.raises(RuntimeError):
        c.complete_json("s", "u")


@pytest.mark.parametrize("key", ["your_groq_api_key_here", "  ", None])
def test_placeholder_keys_are_ignored(key):
    assert not LLMClient(api_key=key).available
    assert config.clean_key("gsk_real") == "gsk_real"


class FakeGroq:
    def __init__(self, outcomes):
        self.outcomes, self.calls = list(outcomes), []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        out = self.outcomes.pop(0)
        if isinstance(out, Exception):
            raise out
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=out))])


def make_client(outcomes):
    c = LLMClient(api_key="gsk_test", model="m")
    c.backoff = 0
    c._client = FakeGroq(outcomes)
    return c


def test_complete_json_success_sends_json_mode():
    c = make_client([json.dumps({"ok": True})])
    assert c.complete_json("sys", "user") == {"ok": True}
    call = c._client.calls[0]
    assert call["response_format"] == {"type": "json_object"} and call["model"] == "m"
    assert call["messages"][0]["role"] == "system"


def test_complete_json_retries_then_succeeds():
    c = make_client([TimeoutError("x"), "not json", '{"a": 2}'])
    assert c.complete_json("s", "u") == {"a": 2} and len(c._client.calls) == 3


def test_complete_json_gives_up():
    c = make_client([RuntimeError("down")] * 3)
    with pytest.raises(RuntimeError, match="failed after 3 attempts"):
        c.complete_json("s", "u")


def test_test_connection():
    assert make_client(['{"ok": true}']).test_connection() == (True, "Connection successful")
    ok, msg = make_client([RuntimeError("bad key")]).test_connection()
    assert not ok and "bad key" in msg
