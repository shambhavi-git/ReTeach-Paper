"""The local model client: no network, a fake transport stands in for Ollama."""

from __future__ import annotations

import io
import json

import pytest

from reteach.llm import (
    DiskCache,
    Image,
    LLMError,
    NoResponse,
    OllamaClient,
    SchemaError,
    Task,
    Tier,
    build_client,
    _OllamaHTTPError,
)

SCHEMA = {
    "type": "object",
    "properties": {"shows": {"type": "string"}, "n": {"type": "integer"}},
    "required": ["shows", "n"],
}


class Transport:
    """Records requests and replays canned Ollama responses."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def __call__(self, url, body, timeout):
        self.requests.append((url, json.loads(json.dumps(body))))
        item = self.responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def reply(content, **extra):
    return {"message": {"content": content}, "prompt_eval_count": 10, "eval_count": 5, **extra}


def client(transport, **kw):
    return OllamaClient(transport=transport, sleep=lambda s: None, models={t: "m:1b" for t in Tier}, **kw)


def test_the_default_backend_is_the_free_local_model(monkeypatch):
    monkeypatch.delenv("RETEACH_BACKEND", raising=False)
    assert isinstance(build_client(cache_dir=None), OllamaClient)


def test_an_unknown_backend_is_refused():
    with pytest.raises(LLMError):
        build_client(cache_dir=None, backend="mystery")


def test_json_is_requested_with_the_schema_and_a_large_context():
    t = Transport(reply('{"shows": "a bar chart", "n": 6}'))
    value = client(t, num_ctx=8000).complete_json("read it", schema=SCHEMA, system="be careful")
    assert value == {"shows": "a bar chart", "n": 6}
    url, body = t.requests[0]
    assert url.endswith("/api/chat")
    assert body["format"] == SCHEMA
    assert body["options"]["num_ctx"] == 8000
    assert body["messages"][0] == {"role": "system", "content": "be careful"}
    assert body["stream"] is False


def test_a_schema_violation_gets_one_retry_with_the_reason_then_fails():
    t = Transport(reply('{"shows": "x"}'), reply('{"shows": "x", "n": 3}'))
    assert client(t).complete_json("q", schema=SCHEMA) == {"shows": "x", "n": 3}
    assert "rejected" in t.requests[1][1]["messages"][-1]["content"]

    t = Transport(reply('{"shows": "x"}'), reply('{"shows": "x"}'))
    with pytest.raises(SchemaError):
        client(t).complete_json("q", schema=SCHEMA)


def test_a_truncated_answer_is_never_accepted():
    t = Transport(reply('{"shows": "x", "n": 1}', done_reason="length"), reply('{"shows": "x", "n": 1}', done_reason="length"))
    with pytest.raises(SchemaError):
        client(t).complete_json("q", schema=SCHEMA)


def test_images_are_downscaled_before_sending():
    from PIL import Image as PILImage

    buf = io.BytesIO()
    PILImage.new("RGB", (3000, 1500), "white").save(buf, format="PNG")
    t = Transport(reply("ok"))
    client(t, image_px=600).complete("look", images=[Image(data=buf.getvalue())])
    import base64

    sent = base64.b64decode(t.requests[0][1]["messages"][-1]["images"][0])
    with PILImage.open(io.BytesIO(sent)) as im:
        assert max(im.size) == 600


def test_transient_failures_retry_and_client_errors_do_not():
    t = Transport(OSError("refused"), _OllamaHTTPError(503, "busy"), reply("fine"))
    assert client(t).complete("q") == "fine"

    t = Transport(_OllamaHTTPError(404, "model not found"))
    with pytest.raises(LLMError, match="model not found"):
        client(t).complete("q")

    t = Transport(OSError("down"), OSError("down"), OSError("down"))
    with pytest.raises(NoResponse):
        client(t).complete("q")


def test_an_empty_answer_is_an_error_not_an_empty_reading():
    with pytest.raises(NoResponse):
        client(Transport(reply("  "))).complete("q")


def test_answers_are_cached_so_a_rerun_is_free(tmp_path):
    t = Transport(reply('{"shows": "x", "n": 1}'))
    c = client(t, cache=DiskCache(tmp_path))
    assert c.complete_json("q", schema=SCHEMA, task=Task.PANEL_READ) == {"shows": "x", "n": 1}
    assert c.complete_json("q", schema=SCHEMA, task=Task.PANEL_READ) == {"shows": "x", "n": 1}
    assert len(t.requests) == 1
    assert c.ledger.cached_calls == 1
    assert c.ledger.cost_usd == 0.0
