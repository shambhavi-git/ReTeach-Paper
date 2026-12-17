"""Tests for the model client layer.

No test here touches the network, and none needs an API key. The real
Anthropic path is exercised through a stub object that has the same shape as
``anthropic.Anthropic`` (``.messages.create``), which is enough to test the
request we build, the retries, the usage accounting and the cache, without
the SDK being installed at all.

The four things worth protecting, in order of how expensive the bug would be:

  1. **Routing.** If a bulk panel read silently went to the strong model, the
     per-paper cost estimate would be wrong by an order of magnitude and
     nothing would fail loudly.
  2. **Caching.** "Analysed once, shared with every reader" only holds if the
     second identical request never reaches the API.
  3. **Cost accounting.** The $1.2-1.7 per paper budget is only a claim we can
     check if the ledger is right.
  4. **FakeClient.** Every other agent's tests depend on it.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach.llm import (  # noqa: E402
    MODEL_IDS,
    PRICES_PER_MTOK,
    TASK_TIERS,
    AnthropicClient,
    CachingClient,
    DiskCache,
    FakeClient,
    Image,
    Ledger,
    LLMError,
    ModelClient,
    NoResponse,
    NullCache,
    RetryPolicy,
    SchemaError,
    SDKNotInstalled,
    Task,
    Tier,
    anthropic_available,
    build_client,
    cache_key,
    is_retryable,
    model_for,
    tier_for,
    validate_against,
)


# ---------------------------------------------------------------------------
# Stubs standing in for the SDK
# ---------------------------------------------------------------------------


class _Block:
    def __init__(self, text, type="text"):
        self.text = text
        self.type = type


class _Usage:
    def __init__(self, input_tokens=100, output_tokens=50, cache_read_input_tokens=0):
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.cache_read_input_tokens = cache_read_input_tokens


class _Response:
    def __init__(self, text="ok", input_tokens=100, output_tokens=50, stop_reason="end_turn"):
        self.content = [_Block(text)]
        self.usage = _Usage(input_tokens, output_tokens)
        self.stop_reason = stop_reason
        self.stop_details = None


class _Messages:
    def __init__(self, outcomes):
        self._outcomes = list(outcomes)
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        outcome = self._outcomes[min(len(self.requests) - 1, len(self._outcomes) - 1)]
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


class _SDK:
    """Shaped like ``anthropic.Anthropic`` as far as this module uses it."""

    def __init__(self, *outcomes):
        self.messages = _Messages(outcomes or [_Response()])


class _RateLimitError(Exception):
    """Named like the SDK's class, because that is how we detect it."""

    def __init__(self, retry_after=None):
        super().__init__("rate limited")
        self.status_code = 429
        self.response = type("R", (), {"headers": {"retry-after": retry_after}})()


class _BadRequestError(Exception):
    def __init__(self):
        super().__init__("bad request")
        self.status_code = 400


def _client(*outcomes, **kwargs):
    kwargs.setdefault("sleep", lambda _s: None)
    return AnthropicClient(client=_SDK(*outcomes), **kwargs)


# ---------------------------------------------------------------------------
# 1. Routing
# ---------------------------------------------------------------------------


class TestRouting:
    """SYNTHESIS section 4: Opus for the argument map, the reviewer pass and
    hard panels; Sonnet for most panel reads; Haiku for citation roles."""

    def test_synthesis_tiers(self):
        assert TASK_TIERS[Task.ARGUMENT_MAP] is Tier.STRONG
        assert TASK_TIERS[Task.REVIEWER_PASS] is Tier.STRONG
        assert TASK_TIERS[Task.HARD_PANEL] is Tier.STRONG
        assert TASK_TIERS[Task.PANEL_READ] is Tier.MID
        assert TASK_TIERS[Task.CITATION_ROLE] is Tier.CHEAP

    def test_every_task_has_a_tier(self):
        # A task with no tier would fall through to a KeyError at run time,
        # in the middle of a paper.
        assert set(TASK_TIERS) == set(Task)

    def test_model_ids_are_real_and_distinct(self):
        ids = [MODEL_IDS[t] for t in Tier]
        assert len(set(ids)) == 3
        for model in ids:
            # Current generation, no invented date suffix.
            assert model.startswith("claude-")
            assert not model[-1].isdigit() or "-" in model
            assert model in PRICES_PER_MTOK, f"{model} has no price, so cost is silently 0"

    def test_tiers_are_ordered_by_price(self):
        strong = PRICES_PER_MTOK[MODEL_IDS[Tier.STRONG]]
        mid = PRICES_PER_MTOK[MODEL_IDS[Tier.MID]]
        cheap = PRICES_PER_MTOK[MODEL_IDS[Tier.CHEAP]]
        assert strong[0] > mid[0] > cheap[0]
        assert strong[1] > mid[1] > cheap[1]

    def test_model_for_accepts_task_tier_or_string(self):
        assert model_for(Task.ARGUMENT_MAP) == MODEL_IDS[Tier.STRONG]
        assert model_for(Tier.CHEAP) == MODEL_IDS[Tier.CHEAP]
        assert model_for("panel_read") == MODEL_IDS[Tier.MID]
        assert model_for("strong") == MODEL_IDS[Tier.STRONG]

    def test_unknown_task_is_an_error_not_a_default(self):
        with pytest.raises(LLMError):
            tier_for("summarise_the_paper")

    def test_the_request_names_the_routed_model(self):
        client = _client(_Response())
        client.complete("read this panel", task=Task.PANEL_READ)
        assert client._client.messages.requests[0]["model"] == MODEL_IDS[Tier.MID]

    def test_hard_panels_escalate_to_the_strong_model(self):
        client = _client(_Response(), _Response())
        client.complete("easy", task=Task.PANEL_READ)
        client.complete("hard", task=Task.HARD_PANEL)
        models = [r["model"] for r in client._client.messages.requests]
        assert models == [MODEL_IDS[Tier.MID], MODEL_IDS[Tier.STRONG]]

    def test_models_can_be_overridden_per_client(self):
        client = _client(_Response(), models={t: "pinned-model" for t in Tier})
        client.complete("x", task=Task.ARGUMENT_MAP)
        assert client._client.messages.requests[0]["model"] == "pinned-model"


# ---------------------------------------------------------------------------
# 2. The request we build
# ---------------------------------------------------------------------------


class TestRequest:
    def test_prompt_and_system(self):
        client = _client(_Response())
        client.complete("what does panel A show?", system="You teach papers.")
        request = client._client.messages.requests[0]
        assert request["system"] == "You teach papers."
        assert request["messages"][0]["role"] == "user"
        assert request["messages"][0]["content"][-1] == {
            "type": "text",
            "text": "what does panel A show?",
        }

    def test_no_system_key_when_none_given(self):
        client = _client(_Response())
        client.complete("x")
        assert "system" not in client._client.messages.requests[0]

    def test_images_are_base64_and_precede_the_question(self):
        client = _client(_Response())
        client.complete("read it", images=[Image(b"\x89PNG-ish", "image/png")])
        content = client._client.messages.requests[0]["messages"][0]["content"]
        assert content[0]["type"] == "image"
        assert content[0]["source"]["media_type"] == "image/png"
        assert content[0]["source"]["type"] == "base64"
        import base64

        assert base64.b64decode(content[0]["source"]["data"]) == b"\x89PNG-ish"
        assert content[1]["type"] == "text"

    def test_several_images_keep_their_order(self):
        client = _client(_Response())
        client.complete(
            "compare",
            images=[Image(b"one"), Image(b"two"), Image(b"three")],
        )
        content = client._client.messages.requests[0]["messages"][0]["content"]
        assert [c["type"] for c in content] == ["image", "image", "image", "text"]

    def test_temperature_is_not_sent_to_models_that_reject_it(self):
        # Current models 400 on `temperature`; sending it would break every call.
        client = _client(_Response())
        client.complete("x", task=Task.PANEL_READ, temperature=0.0)
        assert "temperature" not in client._client.messages.requests[0]

    def test_max_tokens_is_forwarded(self):
        client = _client(_Response())
        client.complete("x", max_tokens=1234)
        assert client._client.messages.requests[0]["max_tokens"] == 1234

    def test_structured_calls_use_output_config_format(self):
        schema = {
            "type": "object",
            "properties": {"role": {"type": "string"}},
            "required": ["role"],
            "additionalProperties": False,
        }
        client = _client(_Response(text='{"role": "supporting"}'))
        value = client.complete_json("classify", schema=schema, task=Task.CITATION_ROLE)
        assert value == {"role": "supporting"}
        request = client._client.messages.requests[0]
        assert request["output_config"]["format"]["type"] == "json_schema"
        assert request["output_config"]["format"]["schema"] == schema
        # And the cheap tier ran it.
        assert request["model"] == MODEL_IDS[Tier.CHEAP]


# ---------------------------------------------------------------------------
# 3. Responses
# ---------------------------------------------------------------------------


class TestResponses:
    def test_text_blocks_are_joined_and_non_text_blocks_skipped(self):
        response = _Response()
        response.content = [
            _Block("", type="thinking"),
            _Block("A shows "),
            _Block("a spectrogram."),
        ]
        client = _client(response)
        assert client.complete("x") == "A shows a spectrogram."

    def test_empty_response_is_an_error_not_an_empty_string(self):
        # Silently returning "" would put an empty panel read into a
        # walkthrough that claims full coverage.
        response = _Response()
        response.content = []
        with pytest.raises(NoResponse):
            _client(response).complete("x")

    def test_a_refusal_is_reported_not_treated_as_text(self):
        response = _Response(text="", stop_reason="refusal")
        response.stop_details = type("D", (), {"category": "bio"})()
        with pytest.raises(NoResponse, match="declined"):
            _client(response).complete("x")

    def test_fenced_json_is_still_parsed(self):
        schema = {"type": "object", "properties": {"n": {"type": "integer"}}}
        client = _client(_Response(text='```json\n{"n": 3}\n```'))
        assert client.complete_json("x", schema=schema) == {"n": 3}

    def test_prose_instead_of_json_raises_schema_error(self):
        client = _client(_Response(text="I think panel A shows a spectrogram."))
        with pytest.raises(SchemaError):
            client.complete_json("x", schema={"type": "object"})

    def test_json_that_breaks_the_schema_is_rejected(self):
        schema = {
            "type": "object",
            "properties": {"panel": {"type": "string"}},
            "required": ["panel", "reading"],
        }
        client = _client(_Response(text='{"panel": "A"}'))
        with pytest.raises(SchemaError, match="reading"):
            client.complete_json("x", schema=schema)


# ---------------------------------------------------------------------------
# 4. Schema checking
# ---------------------------------------------------------------------------


class TestSchema:
    PANEL = {
        "type": "object",
        "properties": {
            "panel": {"type": "string"},
            "claims": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"},
                        "evidence": {"type": "string", "enum": ["caption", "image"]},
                        "span_ids": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["text", "evidence"],
                },
            },
        },
        "required": ["panel", "claims"],
        "additionalProperties": False,
    }

    def test_a_good_value_passes(self):
        validate_against(
            {
                "panel": "A",
                "claims": [
                    {"text": "USVs rise", "evidence": "caption", "span_ids": ["s1"]}
                ],
            },
            self.PANEL,
        )

    def test_missing_required_key_names_the_key(self):
        with pytest.raises(SchemaError, match="claims"):
            validate_against({"panel": "A"}, self.PANEL)

    def test_wrong_type_names_the_path(self):
        with pytest.raises(SchemaError, match=r"\$\.panel"):
            validate_against({"panel": 1, "claims": []}, self.PANEL)

    def test_nested_path_is_reported(self):
        bad = {"panel": "A", "claims": [{"text": "x", "evidence": "guesswork"}]}
        with pytest.raises(SchemaError, match=r"claims\[0\]\.evidence"):
            validate_against(bad, self.PANEL)

    def test_additional_properties_false_is_enforced(self):
        with pytest.raises(SchemaError, match="unexpected key"):
            validate_against(
                {"panel": "A", "claims": [], "confidence": 0.9}, self.PANEL
            )

    def test_booleans_are_not_integers(self):
        with pytest.raises(SchemaError):
            validate_against(True, {"type": "integer"})

    def test_integers_satisfy_number(self):
        validate_against(3, {"type": "number"})

    def test_a_union_type_accepts_either(self):
        validate_against(None, {"type": ["string", "null"]})
        validate_against("x", {"type": ["string", "null"]})
        with pytest.raises(SchemaError):
            validate_against(3, {"type": ["string", "null"]})


# ---------------------------------------------------------------------------
# 5. Caching
# ---------------------------------------------------------------------------


class TestCacheKey:
    BASE = dict(
        model="claude-sonnet-5-5",
        prompt="read panel A",
        system=None,
        images=(),
        max_tokens=4096,
        temperature=None,
    )

    def test_identical_requests_share_a_key(self):
        assert cache_key(**self.BASE) == cache_key(**self.BASE)

    @pytest.mark.parametrize(
        "field,value",
        [
            ("model", "claude-opus-5-5"),
            ("prompt", "read panel B"),
            ("system", "You teach papers."),
            ("max_tokens", 8192),
            ("temperature", 0.0),
        ],
    )
    def test_any_change_changes_the_key(self, field, value):
        changed = dict(self.BASE, **{field: value})
        assert cache_key(**changed) != cache_key(**self.BASE)

    def test_image_bytes_are_part_of_the_key(self):
        a = cache_key(**dict(self.BASE, images=[Image(b"panel-a")]))
        b = cache_key(**dict(self.BASE, images=[Image(b"panel-b")]))
        assert a != b
        assert a != cache_key(**self.BASE)

    def test_same_image_bytes_hit(self):
        a = cache_key(**dict(self.BASE, images=[Image(b"same", "image/png")]))
        b = cache_key(**dict(self.BASE, images=[Image(b"same", "image/png")]))
        assert a == b

    def test_an_image_label_does_not_change_the_key(self):
        # The label is provenance for humans; it is never sent to the model,
        # so it must not cost us a cache miss.
        a = cache_key(**dict(self.BASE, images=[Image(b"x", label="Fig 1a")]))
        b = cache_key(**dict(self.BASE, images=[Image(b"x", label="Figure 1, panel a")]))
        assert a == b

    def test_schema_is_part_of_the_key(self):
        plain = cache_key(**self.BASE)
        structured = cache_key(**self.BASE, schema={"type": "object"})
        assert plain != structured

    def test_schema_key_order_does_not_matter(self):
        one = cache_key(**self.BASE, schema={"type": "object", "required": ["a"]})
        two = cache_key(**self.BASE, schema={"required": ["a"], "type": "object"})
        assert one == two


class TestDiskCache:
    def test_round_trip(self, tmp_path):
        cache = DiskCache(tmp_path / "llm")
        assert cache.get("abc123") is None
        cache.put("abc123", "A shows a spectrogram.")
        assert cache.get("abc123") == "A shows a spectrogram."

    def test_survives_a_new_instance(self, tmp_path):
        DiskCache(tmp_path / "llm").put("k" * 64, "kept")
        assert DiskCache(tmp_path / "llm").get("k" * 64) == "kept"

    def test_metadata_is_kept_alongside_the_response(self, tmp_path):
        cache = DiskCache(tmp_path / "llm")
        cache.put("k" * 64, "text", model="claude-sonnet-5-5", input_tokens=900)
        entry = cache.get_entry("k" * 64)
        assert entry["model"] == "claude-sonnet-5-5"
        assert entry["input_tokens"] == 900

    def test_a_corrupt_entry_is_a_miss_not_a_crash(self, tmp_path):
        cache = DiskCache(tmp_path / "llm")
        cache.put("ff" + "0" * 62, "fine")
        path = cache._path("ff" + "0" * 62)
        path.write_text("{not json", encoding="utf-8")
        assert cache.get("ff" + "0" * 62) is None

    def test_unicode_survives(self, tmp_path):
        cache = DiskCache(tmp_path / "llm")
        cache.put("a" * 64, "Ca²⁺ imaging, n = 12 — see Fig. 1a′")
        assert cache.get("a" * 64) == "Ca²⁺ imaging, n = 12 — see Fig. 1a′"

    def test_clear_removes_everything(self, tmp_path):
        cache = DiskCache(tmp_path / "llm")
        cache.put("b" * 64, "x")
        cache.clear()
        assert cache.get("b" * 64) is None


class TestCachingInTheClient:
    def test_a_repeat_run_never_reaches_the_api(self, tmp_path):
        """'Papers are analysed once and shared' only holds if this is true."""
        cache = DiskCache(tmp_path / "llm")
        sdk = _SDK(_Response(text="A shows a spectrogram."))
        first = AnthropicClient(client=sdk, cache=cache, sleep=lambda _s: None)
        assert first.complete("read panel A") == "A shows a spectrogram."
        assert len(sdk.messages.requests) == 1

        # A fresh client, as a later run of the pipeline would be.
        sdk2 = _SDK(_Response(text="SHOULD NOT BE CALLED"))
        second = AnthropicClient(client=sdk2, cache=cache, sleep=lambda _s: None)
        assert second.complete("read panel A") == "A shows a spectrogram."
        assert sdk2.messages.requests == []

    def test_a_cache_hit_costs_nothing(self, tmp_path):
        cache = DiskCache(tmp_path / "llm")
        AnthropicClient(client=_SDK(_Response()), cache=cache).complete("x")
        second = AnthropicClient(client=_SDK(_Response()), cache=cache)
        second.complete("x")
        assert second.ledger.cost_usd == 0.0
        assert second.ledger.cached_calls == 1
        assert second.ledger.calls == 1

    def test_a_different_prompt_is_a_miss(self, tmp_path):
        cache = DiskCache(tmp_path / "llm")
        sdk = _SDK(_Response(text="one"), _Response(text="two"))
        client = AnthropicClient(client=sdk, cache=cache)
        assert client.complete("panel A") == "one"
        assert client.complete("panel B") == "two"
        assert len(sdk.messages.requests) == 2

    def test_the_same_prompt_on_a_different_tier_is_a_miss(self, tmp_path):
        # A hard panel re-read on the strong model must not return the mid
        # model's earlier answer.
        cache = DiskCache(tmp_path / "llm")
        sdk = _SDK(_Response(text="sonnet read"), _Response(text="opus read"))
        client = AnthropicClient(client=sdk, cache=cache)
        assert client.complete("panel A", task=Task.PANEL_READ) == "sonnet read"
        assert client.complete("panel A", task=Task.HARD_PANEL) == "opus read"

    def test_structured_results_cache_too(self, tmp_path):
        schema = {"type": "object", "properties": {"role": {"type": "string"}}}
        cache = DiskCache(tmp_path / "llm")
        sdk = _SDK(_Response(text='{"role": "supporting"}'))
        client = AnthropicClient(client=sdk, cache=cache)
        assert client.complete_json("classify", schema=schema) == {"role": "supporting"}
        sdk2 = _SDK(_Response(text='{"role": "WRONG"}'))
        again = AnthropicClient(client=sdk2, cache=cache)
        assert again.complete_json("classify", schema=schema) == {"role": "supporting"}
        assert sdk2.messages.requests == []

    def test_null_cache_always_calls(self):
        sdk = _SDK(_Response(), _Response())
        client = AnthropicClient(client=sdk, cache=NullCache())
        client.complete("x")
        client.complete("x")
        assert len(sdk.messages.requests) == 2

    def test_caching_wrapper_shields_any_client(self, tmp_path):
        inner = FakeClient({"panel A": "A shows a spectrogram."})
        client = CachingClient(inner, DiskCache(tmp_path / "llm"))
        assert client.complete("read panel A") == "A shows a spectrogram."
        assert client.complete("read panel A") == "A shows a spectrogram."
        assert len(inner.calls) == 1
        assert client.ledger.cached_calls == 1

    def test_caching_wrapper_handles_json(self, tmp_path):
        schema = {"type": "object", "properties": {"role": {"type": "string"}}}
        inner = FakeClient({"classify": {"role": "supporting"}})
        client = CachingClient(inner, DiskCache(tmp_path / "llm"))
        assert client.complete_json("classify this", schema=schema) == {
            "role": "supporting"
        }
        assert client.complete_json("classify this", schema=schema) == {
            "role": "supporting"
        }
        assert len(inner.calls) == 1


# ---------------------------------------------------------------------------
# 6. Cost accounting
# ---------------------------------------------------------------------------


class TestLedger:
    def test_tokens_are_recorded_from_the_response(self):
        client = _client(_Response(input_tokens=1500, output_tokens=400))
        client.complete("x", task=Task.PANEL_READ)
        assert client.ledger.input_tokens == 1500
        assert client.ledger.output_tokens == 400
        assert client.ledger.calls == 1

    def test_totals_accumulate_across_calls(self):
        client = _client(
            _Response(input_tokens=1000, output_tokens=100),
            _Response(input_tokens=2000, output_tokens=200),
        )
        client.complete("a", task=Task.PANEL_READ)
        client.complete("b", task=Task.PANEL_READ)
        assert client.ledger.input_tokens == 3000
        assert client.ledger.output_tokens == 300
        assert client.ledger.calls == 2

    def test_cost_uses_the_price_of_the_model_that_ran(self):
        client = _client(_Response(input_tokens=1_000_000, output_tokens=1_000_000))
        client.complete("x", task=Task.CITATION_ROLE)
        price_in, price_out = PRICES_PER_MTOK[MODEL_IDS[Tier.CHEAP]]
        assert client.ledger.cost_usd == pytest.approx(price_in + price_out)

    def test_cost_is_split_by_model(self):
        client = _client(
            _Response(input_tokens=1_000_000, output_tokens=0),
            _Response(input_tokens=1_000_000, output_tokens=0),
        )
        client.complete("a", task=Task.ARGUMENT_MAP)
        client.complete("b", task=Task.CITATION_ROLE)
        by_model = client.ledger.by_model
        assert set(by_model) == {MODEL_IDS[Tier.STRONG], MODEL_IDS[Tier.CHEAP]}
        assert by_model[MODEL_IDS[Tier.STRONG]].cost_usd > by_model[
            MODEL_IDS[Tier.CHEAP]
        ].cost_usd

    def test_cost_is_split_by_task(self):
        client = _client(_Response(), _Response(), _Response())
        client.complete("a", task=Task.PANEL_READ)
        client.complete("b", task=Task.PANEL_READ)
        client.complete("c", task=Task.REVIEWER_PASS)
        assert client.ledger.by_task["panel_read"].calls == 2
        assert client.ledger.by_task["reviewer_pass"].calls == 1

    def test_a_whole_paper_can_be_checked_against_the_budget(self):
        """The research budgeted $1.2-1.7 per paper. This is the shape of the
        measurement that tells us whether that held."""
        ledger = Ledger()
        # 40 panel reads on the mid model, ~6k in / ~600 out each.
        for _ in range(40):
            ledger.record(
                model=MODEL_IDS[Tier.MID],
                task=Task.PANEL_READ,
                input_tokens=6000,
                output_tokens=600,
            )
        # One argument map and one reviewer pass on the strong model.
        for _ in range(2):
            ledger.record(
                model=MODEL_IDS[Tier.STRONG],
                task=Task.REVIEWER_PASS,
                input_tokens=40_000,
                output_tokens=4000,
            )
        assert ledger.calls == 42
        assert 0.1 < ledger.cost_usd < 3.0, ledger.summary()

    def test_a_failed_call_is_not_billed(self):
        client = FakeClient({"boom": ValueError("nope")})
        with pytest.raises(ValueError):
            client.complete("boom")
        assert client.ledger.calls == 0

    def test_reset_clears_everything(self):
        ledger = Ledger()
        ledger.record(model="claude-opus-5-5", input_tokens=10, output_tokens=5)
        ledger.reset()
        assert ledger.calls == 0
        assert ledger.cost_usd == 0.0

    def test_summary_names_each_model(self):
        client = _client(_Response(), _Response())
        client.complete("a", task=Task.ARGUMENT_MAP)
        client.complete("b", task=Task.PANEL_READ)
        text = client.ledger.summary()
        assert MODEL_IDS[Tier.STRONG] in text
        assert MODEL_IDS[Tier.MID] in text
        assert "$" in text

    def test_an_unknown_model_costs_zero_rather_than_crashing(self):
        ledger = Ledger()
        ledger.record(model="claude-future-9", input_tokens=1000, output_tokens=100)
        assert ledger.cost_usd == 0.0
        assert ledger.calls == 1

    def test_a_shared_ledger_totals_several_clients(self):
        ledger = Ledger()
        a = FakeClient({"x": "one"}, ledger=ledger)
        b = FakeClient({"y": "two"}, ledger=ledger)
        a.complete("x")
        b.complete("y")
        assert ledger.calls == 2


# ---------------------------------------------------------------------------
# 7. Retries
# ---------------------------------------------------------------------------


class TestRetries:
    def test_a_rate_limit_is_retried_and_then_succeeds(self):
        sdk = _SDK(_RateLimitError(), _Response(text="second time"))
        client = AnthropicClient(client=sdk, sleep=lambda _s: None)
        assert client.complete("x") == "second time"
        assert len(sdk.messages.requests) == 2

    def test_retries_stop_at_the_attempt_ceiling(self):
        sdk = _SDK(_RateLimitError())
        client = AnthropicClient(
            client=sdk, retry=RetryPolicy(attempts=3), sleep=lambda _s: None
        )
        with pytest.raises(NoResponse, match="3 attempts"):
            client.complete("x")
        assert len(sdk.messages.requests) == 3

    def test_a_bad_request_is_not_retried(self):
        # Retrying a 400 just burns the rate limit; the request is wrong.
        sdk = _SDK(_BadRequestError())
        client = AnthropicClient(client=sdk, sleep=lambda _s: None)
        with pytest.raises(_BadRequestError):
            client.complete("x")
        assert len(sdk.messages.requests) == 1

    def test_which_errors_are_retryable(self):
        assert is_retryable(_RateLimitError())
        assert not is_retryable(_BadRequestError())
        assert is_retryable(type("OverloadedError", (Exception,), {})())
        assert is_retryable(type("APIConnectionError", (Exception,), {})())
        assert not is_retryable(ValueError("a bug in our own code"))

    def test_backoff_grows(self):
        policy = RetryPolicy(base_delay=1.0, max_delay=100.0, jitter=0.0)
        assert policy.delay_for(1) == 1.0
        assert policy.delay_for(2) == 2.0
        assert policy.delay_for(3) == 4.0

    def test_backoff_is_capped(self):
        policy = RetryPolicy(base_delay=1.0, max_delay=5.0, jitter=0.0)
        assert policy.delay_for(10) == 5.0

    def test_retry_after_header_is_honoured(self):
        policy = RetryPolicy(base_delay=1.0, max_delay=100.0, jitter=0.0)
        assert policy.delay_for(1, retry_after=7.0) == 7.0

    def test_jitter_spreads_parallel_retries(self):
        policy = RetryPolicy(base_delay=1.0, jitter=0.5)
        delays = {policy.delay_for(1) for _ in range(20)}
        assert len(delays) > 1
        assert all(1.0 <= d <= 1.5 for d in delays)

    def test_waits_happen_between_attempts(self):
        waits = []
        sdk = _SDK(_RateLimitError(), _RateLimitError(), _Response(text="ok"))
        client = AnthropicClient(
            client=sdk, retry=RetryPolicy(jitter=0.0), sleep=waits.append
        )
        assert client.complete("x") == "ok"
        assert waits == [1.0, 2.0]

    def test_a_retried_call_is_billed_once(self):
        sdk = _SDK(_RateLimitError(), _Response(input_tokens=100, output_tokens=10))
        client = AnthropicClient(client=sdk, sleep=lambda _s: None)
        client.complete("x")
        assert client.ledger.calls == 1
        assert client.ledger.input_tokens == 100


# ---------------------------------------------------------------------------
# 8. FakeClient -- every other agent's tests depend on this
# ---------------------------------------------------------------------------


class TestFakeClient:
    def test_substring_match(self):
        client = FakeClient({"panel A": "A shows a spectrogram."})
        assert client.complete("Read panel A of figure 2") == "A shows a spectrogram."

    def test_the_longest_matching_key_wins(self):
        client = FakeClient({"panel": "generic", "panel A of figure 2": "specific"})
        assert client.complete("Read panel A of figure 2") == "specific"
        assert client.complete("Read panel B") == "generic"

    def test_the_system_prompt_is_matched_too(self):
        client = FakeClient({"reviewer": "critique"})
        assert client.complete("anything", system="You are a reviewer.") == "critique"

    def test_default_when_nothing_matches(self):
        client = FakeClient({"x": "y"}, default="nothing to say")
        assert client.complete("unrelated") == "nothing to say"

    def test_strict_mode_refuses_to_guess(self):
        client = FakeClient({"panel A": "y"}, strict=True)
        with pytest.raises(LLMError, match="no response matching"):
            client.complete("unrelated prompt text")

    def test_a_dict_response_is_serialised_for_complete_json(self):
        schema = {"type": "object", "properties": {"role": {"type": "string"}}}
        client = FakeClient({"classify": {"role": "supporting"}})
        assert client.complete_json("classify this", schema=schema) == {
            "role": "supporting"
        }

    def test_complete_json_still_checks_the_schema(self):
        # A test that feeds the fake a value its own schema rejects should
        # fail loudly, not pass and mislead.
        schema = {
            "type": "object",
            "properties": {"role": {"type": "string"}},
            "required": ["role"],
        }
        client = FakeClient({"classify": {"not_role": "x"}})
        with pytest.raises(SchemaError):
            client.complete_json("classify this", schema=schema)

    def test_a_callable_response_sees_the_call(self):
        client = FakeClient(
            {"panel": lambda call: f"{call.model} read {len(call.images)} image(s)"}
        )
        out = client.complete("panel A", images=[Image(b"x")], task=Task.HARD_PANEL)
        assert out == f"{MODEL_IDS[Tier.STRONG]} read 1 image(s)"

    def test_an_exception_response_is_raised(self):
        client = FakeClient({"boom": TimeoutError("network down")})
        with pytest.raises(TimeoutError):
            client.complete("boom")

    def test_a_sequence_gives_a_different_answer_each_time(self):
        client = FakeClient(sequence={"panel": ["first", "second", "third"]})
        assert client.complete("panel A") == "first"
        assert client.complete("panel A") == "second"
        assert client.complete("panel A") == "third"
        # Exhausted sequences repeat the last value rather than falling
        # through to the default, so a loop of unknown length stays stable.
        assert client.complete("panel A") == "third"

    def test_calls_are_recorded_in_order(self):
        client = FakeClient(default="ok")
        client.complete("first", system="sys", max_tokens=99)
        client.complete("second", task=Task.CITATION_ROLE)
        assert client.prompts == ["first", "second"]
        assert client.calls[0].system == "sys"
        assert client.calls[0].max_tokens == 99
        assert client.calls[1].task is Task.CITATION_ROLE

    def test_routing_is_recorded_so_tests_can_assert_on_it(self):
        client = FakeClient(default="ok")
        client.complete("a", task=Task.PANEL_READ)
        client.complete("b", task=Task.ARGUMENT_MAP)
        client.complete("c", task=Task.CITATION_ROLE)
        assert client.models_used == [
            MODEL_IDS[Tier.MID],
            MODEL_IDS[Tier.STRONG],
            MODEL_IDS[Tier.CHEAP],
        ]
        assert [c.tier for c in client.calls] == [Tier.MID, Tier.STRONG, Tier.CHEAP]

    def test_images_are_recorded(self):
        client = FakeClient(default="ok")
        client.complete("read", images=[Image(b"png-bytes", label="Fig 1a")])
        assert client.calls[0].images[0].label == "Fig 1a"
        assert client.calls[0].images[0].data == b"png-bytes"

    def test_the_schema_is_recorded(self):
        schema = {"type": "object"}
        client = FakeClient({"x": {}})
        client.complete_json("x", schema=schema)
        assert client.calls[0].schema == schema

    def test_it_keeps_a_ledger_like_the_real_thing(self):
        client = FakeClient({"panel": "A shows a spectrogram of the call."})
        client.complete("read panel A", task=Task.PANEL_READ)
        assert client.ledger.calls == 1
        assert client.ledger.input_tokens > 0
        assert client.ledger.output_tokens > 0
        assert client.ledger.cost_usd > 0

    def test_images_add_to_the_estimated_input(self):
        text_only = FakeClient(default="ok")
        text_only.complete("read")
        with_image = FakeClient(default="ok")
        with_image.complete("read", images=[Image(b"x")])
        assert with_image.ledger.input_tokens > text_only.ledger.input_tokens

    def test_it_satisfies_the_protocol(self):
        # The point of the protocol is that call sites can be typed against
        # it and tested with the fake.
        client: ModelClient = FakeClient(default="ok")
        assert client.complete("x") == "ok"
        assert isinstance(client.ledger, Ledger)

    def test_the_real_client_satisfies_the_protocol_too(self):
        client: ModelClient = _client(_Response(text="ok"))
        assert client.complete("x") == "ok"

    def test_models_can_be_pinned_for_a_test(self):
        client = FakeClient(default="ok", models={t: "test-model" for t in Tier})
        client.complete("x", task=Task.ARGUMENT_MAP)
        assert client.models_used == ["test-model"]


# ---------------------------------------------------------------------------
# 9. No network, no key
# ---------------------------------------------------------------------------


class TestOffline:
    def test_the_module_imports_without_the_sdk(self):
        import reteach.llm  # noqa: F401

    def test_no_api_key_is_needed_for_any_of_this(self, monkeypatch):
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
        client = FakeClient({"x": "y"})
        assert client.complete("x") == "y"
        assert _client(_Response(text="z")).complete("q") == "z"

    def test_the_module_never_reads_a_key_itself(self):
        """Credentials are the SDK's business.

        If this module grew a key parameter or read the environment variable
        itself, a key could end up in a cache file, a repr or a log line. The
        docstrings may name the variable; the code must not touch it. This
        checks the code by walking the AST rather than grepping the text.
        """
        import ast

        source = (ROOT / "src" / "reteach" / "llm.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        secrets = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "api_key", "auth_token"}

        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and node.value in secrets:
                raise AssertionError(f"llm.py mentions {node.value!r} in code")
            if isinstance(node, ast.keyword) and node.arg in secrets:
                raise AssertionError(f"llm.py passes {node.arg} as an argument")
            if isinstance(node, ast.arg) and node.arg in secrets:
                raise AssertionError(f"llm.py accepts {node.arg} as a parameter")

    @pytest.mark.skipif(
        anthropic_available(), reason="the anthropic SDK is installed here"
    )
    def test_a_clear_error_when_the_sdk_is_missing(self):
        with pytest.raises(SDKNotInstalled, match="not installed"):
            AnthropicClient()
        with pytest.raises(SDKNotInstalled):
            build_client(backend="anthropic")

    def test_an_injected_client_needs_no_sdk(self):
        # This is how the project's own tests reach the real request-building
        # code without the package being installed.
        assert _client(_Response(text="fine")).complete("x") == "fine"
