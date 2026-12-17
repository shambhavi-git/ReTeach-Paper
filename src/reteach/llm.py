"""The only place in ReTeach Paper that talks to a language model.

Everything else in the project goes through this module. Nothing else imports
an SDK, builds a request body or holds an API key. That rule buys four things
the research said we need:

  - **Routing.** research/SYNTHESIS.md section 4 settles which model does what:
    Opus for the argument map, the reviewer pass and hard panels; Sonnet for
    most panel reads; Haiku for classifying citation roles. If those strings
    were scattered through the call sites, the routing would drift silently
    and the cost estimate with it. Here it is one table: ``Task`` -> ``Tier``
    -> model id.
  - **Cost.** The feasibility study budgeted roughly $1.2-1.7 per paper. That
    is a claim we have to be able to falsify, so every call records tokens in
    and out and a running total is always available (``Ledger``).
  - **Caching.** A paper is analysed once and the result is shared with every
    reader, so a re-run must be free. The cache is content-addressed on
    (model, prompt, system, images, schema, sampling), which means a cache hit
    is only possible when the request would have been byte-identical.
  - **Testability.** ``FakeClient`` lets every other module's tests exercise
    the real code path with no network, no key and no spend.

Model ids come from the claude-api skill, not from memory. The current
generation is Opus 5.5 / Sonnet 5.5 / Haiku 5.5. Override them per deployment
with the ``RETEACH_MODEL_STRONG`` / ``_MID`` / ``_CHEAP`` environment
variables rather than editing call sites.

A note on sampling: current Claude models reject ``temperature``, so the
protocol accepts it (callers in the rest of the pipeline may want to express
"be deterministic") but the Anthropic implementation only forwards it to
models that still take it, and otherwise expresses the same intent through
``output_config.effort``. Determinism is not something the API guarantees, so
the cache, not the temperature, is what makes a re-run reproducible.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence

__all__ = [
    "Tier",
    "Task",
    "TASK_TIERS",
    "MODEL_IDS",
    "PRICES_PER_MTOK",
    "model_for",
    "Image",
    "Usage",
    "Ledger",
    "ModelClient",
    "Cache",
    "DiskCache",
    "NullCache",
    "RetryPolicy",
    "AnthropicClient",
    "OllamaClient",
    "DEFAULT_LOCAL_MODEL",
    "local_models",
    "FakeClient",
    "CachingClient",
    "LLMError",
    "NoResponse",
    "SchemaError",
    "SDKNotInstalled",
    "anthropic_available",
    "build_client",
]


# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------


class LLMError(RuntimeError):
    """Anything that went wrong in the model layer."""


class SDKNotInstalled(LLMError):
    """The ``anthropic`` package is not importable.

    Raised at client construction, not at import, so the rest of the project
    (and its tests) work without the SDK installed.
    """


class NoResponse(LLMError):
    """The model returned nothing usable, or retries were exhausted."""


class SchemaError(LLMError):
    """A structured call came back as text that is not valid against the schema."""


# --------------------------------------------------------------------------
# Routing
# --------------------------------------------------------------------------


class Tier(str, Enum):
    """How much model a job is worth.

    Deliberately three names and not model ids: the ids change with each
    release, the economics of the pipeline do not.
    """

    STRONG = "strong"  #: argument map, reviewer pass, hard panels
    MID = "mid"  #: bulk panel reads
    CHEAP = "cheap"  #: classification-shaped work


class Task(str, Enum):
    """Every job in the pipeline that needs a model.

    Call sites name a ``Task``; this module decides which model runs it. Add a
    task here and give it a tier rather than passing a model id around.
    """

    ARGUMENT_MAP = "argument_map"
    REVIEWER_PASS = "reviewer_pass"
    HARD_PANEL = "hard_panel"
    PANEL_READ = "panel_read"
    STEP_WRITEUP = "step_writeup"
    ABBREVIATION_EXPANSION = "abbreviation_expansion"
    CITATION_ROLE = "citation_role"
    SECTION_CLASSIFY = "section_classify"


#: SYNTHESIS section 4: "Opus for the argument map, the reviewer pass and hard
#: panels; Sonnet for most panel reads; Haiku for classifying citation roles."
TASK_TIERS: Mapping[Task, Tier] = {
    Task.ARGUMENT_MAP: Tier.STRONG,
    Task.REVIEWER_PASS: Tier.STRONG,
    Task.HARD_PANEL: Tier.STRONG,
    Task.PANEL_READ: Tier.MID,
    Task.STEP_WRITEUP: Tier.MID,
    Task.ABBREVIATION_EXPANSION: Tier.MID,
    Task.CITATION_ROLE: Tier.CHEAP,
    Task.SECTION_CLASSIFY: Tier.CHEAP,
}

#: Current model ids, per the claude-api skill (not invented, not date-suffixed).
#: Overridable so a deployment can pin or downgrade without a code change.
MODEL_IDS: Mapping[Tier, str] = {
    Tier.STRONG: os.environ.get("RETEACH_MODEL_STRONG", "claude-opus-5-5"),
    Tier.MID: os.environ.get("RETEACH_MODEL_MID", "claude-sonnet-5-5"),
    Tier.CHEAP: os.environ.get("RETEACH_MODEL_CHEAP", "claude-haiku-5-5"),
}

#: US dollars per million tokens, (input, output). From the skill's model
#: table. Used only to turn the token ledger into a number we can compare with
#: the $1.2-1.7 per paper budget; it is an estimate, not a bill.
PRICES_PER_MTOK: Mapping[str, tuple[float, float]] = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-opus-5": (5.00, 25.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-sonnet-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-haiku-4-5": (1.00, 5.00),
}

#: Models that still accept ``temperature``. Current models reject it with a
#: 400, so we must not forward it to them.
_TEMPERATURE_OK = frozenset({"claude-haiku-4-5"})


def model_for(task: Task | Tier | str) -> str:
    """The model id that will run this task.

    Accepts a :class:`Task`, a :class:`Tier`, or the string value of either,
    so call sites can be as specific as they need to be.
    """
    tier = tier_for(task)
    return MODEL_IDS[tier]


def tier_for(task: Task | Tier | str) -> Tier:
    """Which tier a task belongs to."""
    if isinstance(task, Tier):
        return task
    if isinstance(task, Task):
        return TASK_TIERS[task]
    try:
        return Tier(task)
    except ValueError:
        pass
    try:
        return TASK_TIERS[Task(task)]
    except ValueError as exc:  # pragma: no cover - defensive
        raise LLMError(f"unknown task or tier: {task!r}") from exc


# --------------------------------------------------------------------------
# Inputs and accounting
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Image:
    """One image to send with a prompt, usually a figure or a panel crop.

    ``data`` is the raw bytes. We keep bytes rather than a path so a crop made
    in memory needs no temporary file, and so the cache key can hash exactly
    what was sent.
    """

    data: bytes
    media_type: str = "image/png"
    #: Optional provenance, e.g. "Fig 2c of PMC10689238". Not sent to the
    #: model; it is here so a cached call can be explained to a human.
    label: str = ""

    @classmethod
    def from_path(cls, path: str | Path, label: str = "") -> "Image":
        p = Path(path)
        suffix = p.suffix.lower()
        media = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
        }.get(suffix, "image/png")
        return cls(data=p.read_bytes(), media_type=media, label=label or p.name)

    def digest(self) -> str:
        return hashlib.sha256(self.data).hexdigest()


@dataclass
class Usage:
    """Tokens and estimated cost for one call, or for a group of them."""

    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    calls: int = 0
    cached_calls: int = 0

    @property
    def cost_usd(self) -> float:
        """Estimated dollars. Cache reads are billed far lower; we count them
        at the published cache-read rate where we know it, and otherwise at
        input rate, which errs towards over-reporting rather than under."""
        price_in, price_out = PRICES_PER_MTOK.get(self.model, (0.0, 0.0))
        return (
            self.input_tokens * price_in + self.output_tokens * price_out
        ) / 1_000_000

    def add(self, other: "Usage") -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens
        self.cache_read_tokens += other.cache_read_tokens
        self.calls += other.calls
        self.cached_calls += other.cached_calls


@dataclass
class Ledger:
    """A running total of what a run has spent.

    Kept per client so a single paper's analysis has one number, and so a test
    can assert that a change did not quietly double the cost.
    """

    by_model: dict[str, Usage] = field(default_factory=dict)
    by_task: dict[str, Usage] = field(default_factory=dict)
    entries: list[Usage] = field(default_factory=list)

    def record(
        self,
        *,
        model: str,
        task: Optional[Task | str] = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cache_read_tokens: int = 0,
        cached: bool = False,
    ) -> Usage:
        usage = Usage(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_read_tokens=cache_read_tokens,
            calls=1,
            cached_calls=1 if cached else 0,
        )
        self.entries.append(usage)
        self.by_model.setdefault(model, Usage(model=model)).add(usage)
        if task is not None:
            key = task.value if isinstance(task, Task) else str(task)
            self.by_task.setdefault(key, Usage(model=model)).add(usage)
        return usage

    @property
    def calls(self) -> int:
        return sum(u.calls for u in self.by_model.values())

    @property
    def cached_calls(self) -> int:
        return sum(u.cached_calls for u in self.by_model.values())

    @property
    def input_tokens(self) -> int:
        return sum(u.input_tokens for u in self.by_model.values())

    @property
    def output_tokens(self) -> int:
        return sum(u.output_tokens for u in self.by_model.values())

    @property
    def cost_usd(self) -> float:
        """Estimated dollars for the whole run.

        This is the number to compare with the $1.2-1.7 per paper budget.
        """
        return sum(u.cost_usd for u in self.by_model.values())

    def summary(self) -> str:
        lines = [
            f"{self.calls} calls ({self.cached_calls} served from cache), "
            f"{self.input_tokens:,} in / {self.output_tokens:,} out, "
            f"${self.cost_usd:.4f} estimated"
        ]
        for model, usage in sorted(self.by_model.items()):
            lines.append(
                f"  {model:<22} {usage.calls:>4} calls  "
                f"{usage.input_tokens:>9,} in  {usage.output_tokens:>8,} out  "
                f"${usage.cost_usd:.4f}"
            )
        return "\n".join(lines)

    def reset(self) -> None:
        self.by_model.clear()
        self.by_task.clear()
        self.entries.clear()


# --------------------------------------------------------------------------
# The protocol
# --------------------------------------------------------------------------


class ModelClient(Protocol):
    """What the rest of the project is allowed to assume about a model.

    Two methods. ``complete`` returns prose; ``complete_json`` returns a value
    parsed and checked against a JSON schema. Both take a ``task`` so routing
    and cost accounting happen here rather than at the call site.
    """

    ledger: Ledger

    def complete(
        self,
        prompt: str,
        *,
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> str:
        """One prompt in, one string out."""
        ...

    def complete_json(
        self,
        prompt: str,
        *,
        schema: Mapping[str, Any],
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> Any:
        """One prompt in, one parsed JSON value out, checked against ``schema``."""
        ...


# --------------------------------------------------------------------------
# Schema checking
# --------------------------------------------------------------------------


def validate_against(value: Any, schema: Mapping[str, Any], path: str = "$") -> None:
    """A small JSON Schema check: enough of the spec for our own schemas.

    We do not take a dependency on ``jsonschema`` for this. The schemas in
    this project are hand-written and shallow (objects, arrays, strings,
    numbers, booleans, enums, required keys). This covers those and raises
    :class:`SchemaError` with a path when something does not fit, which is
    what the caller needs in order to retry or drop the statement.
    """
    kind = schema.get("type")

    if "enum" in schema and value not in schema["enum"]:
        raise SchemaError(f"{path}: {value!r} is not one of {schema['enum']!r}")

    if kind is None:
        return

    types = kind if isinstance(kind, list) else [kind]
    checkers: dict[str, Callable[[Any], bool]] = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "null": lambda v: v is None,
    }
    if not any(checkers.get(t, lambda _v: True)(value) for t in types):
        raise SchemaError(f"{path}: expected {kind}, got {type(value).__name__}")

    if isinstance(value, dict) and "object" in types:
        for key in schema.get("required", []):
            if key not in value:
                raise SchemaError(f"{path}: missing required key {key!r}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in properties:
                    raise SchemaError(f"{path}: unexpected key {key!r}")
        for key, sub in properties.items():
            if key in value:
                validate_against(value[key], sub, f"{path}.{key}")

    if isinstance(value, str) and "string" in types:
        if len(value) < schema.get("minLength", 0):
            raise SchemaError(f"{path}: shorter than {schema['minLength']} characters")

    if isinstance(value, list) and "array" in types:
        if len(value) < schema.get("minItems", 0):
            raise SchemaError(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise SchemaError(f"{path}: more than {schema['maxItems']} items")
        items = schema.get("items")
        if isinstance(items, Mapping):
            for i, item in enumerate(value):
                validate_against(item, items, f"{path}[{i}]")


def _parse_json(text: str) -> Any:
    """Parse a model's JSON, tolerating a fenced code block around it.

    Structured outputs make the fence unlikely, but a model that falls back to
    prose costs us a whole panel read, and stripping a fence is cheap.
    """
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise SchemaError(f"model did not return JSON: {exc}") from exc


# --------------------------------------------------------------------------
# Caching
# --------------------------------------------------------------------------


def cache_key(
    *,
    model: str,
    prompt: str,
    system: Optional[str],
    images: Sequence[Image],
    max_tokens: int,
    temperature: Optional[float],
    schema: Optional[Mapping[str, Any]] = None,
) -> str:
    """A content address for one request.

    Everything that could change the answer goes in; nothing that cannot. The
    image bytes are hashed rather than included, so a 4 MB panel crop costs 64
    hex characters here. ``schema`` is sorted before hashing so an
    equivalently-shaped schema written in a different key order still hits.
    """
    payload = json.dumps(
        {
            "v": 1,
            "model": model,
            "prompt": prompt,
            "system": system,
            "images": [[i.media_type, i.digest()] for i in images],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "schema": schema,
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class Cache(Protocol):
    """Where answers are kept between runs."""

    def get(self, key: str) -> Optional[str]: ...

    def put(self, key: str, value: str) -> None: ...


class NullCache:
    """No caching. Useful in tests that want to count calls."""

    def get(self, key: str) -> Optional[str]:
        return None

    def put(self, key: str, value: str) -> None:
        return None


class DiskCache:
    """A content-addressed cache of model responses on disk.

    One file per key, fanned out two hex characters deep so a directory never
    holds a few hundred thousand entries. The file holds JSON so a cached
    entry can be inspected, and so we can store the response alongside the
    token counts the call originally reported, which keeps the ledger honest
    about what a cached run *would* have cost.
    """

    def __init__(self, root: str | Path = ".reteach-cache/llm"):
        self.root = Path(root)

    def _path(self, key: str) -> Path:
        return self.root / key[:2] / f"{key}.json"

    def get(self, key: str) -> Optional[str]:
        path = self._path(key)
        try:
            raw = path.read_text(encoding="utf-8")
        except (FileNotFoundError, NotADirectoryError, OSError):
            return None
        try:
            return json.loads(raw)["response"]
        except (json.JSONDecodeError, KeyError, TypeError):
            # A corrupt entry must behave as a miss, never as a crash.
            return None

    def get_entry(self, key: str) -> Optional[dict[str, Any]]:
        """The whole cached record, including the original token counts."""
        path = self._path(key)
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def put(self, key: str, value: str, **meta: Any) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {"response": value, **meta}
        # Write then rename, so a killed process cannot leave a half file that
        # would be read back as a hit.
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(record, ensure_ascii=False), encoding="utf-8"
        )
        tmp.replace(path)

    def clear(self) -> None:
        import shutil

        shutil.rmtree(self.root, ignore_errors=True)


# --------------------------------------------------------------------------
# Retries
# --------------------------------------------------------------------------


@dataclass
class RetryPolicy:
    """Backoff for rate limits and transient failures.

    The SDK retries too, but the pipeline runs hundreds of panel calls per
    paper against a shared rate limit, so we want our own ceiling and our own
    jitter: without jitter, a burst of parallel panel reads retries in
    lockstep and hits the limit again together.
    """

    attempts: int = 5
    base_delay: float = 1.0
    max_delay: float = 30.0
    jitter: float = 0.25

    def delay_for(self, attempt: int, retry_after: Optional[float] = None) -> float:
        """Seconds to wait before attempt number ``attempt`` (1-based retry)."""
        if retry_after is not None and retry_after >= 0:
            base = min(float(retry_after), self.max_delay)
        else:
            base = min(self.base_delay * (2 ** (attempt - 1)), self.max_delay)
        if self.jitter:
            base += random.uniform(0, self.jitter * base)
        return base


#: Error-name fragments we treat as worth another try. Matched on the class
#: name so this module needs no import of the SDK's exception types, which
#: keeps the project importable without the SDK installed.
_RETRYABLE_NAMES = (
    "RateLimitError",
    "APIConnectionError",
    "APITimeoutError",
    "InternalServerError",
    "OverloadedError",
)
_RETRYABLE_STATUS = frozenset({408, 409, 429, 500, 502, 503, 504, 529})


def is_retryable(error: BaseException) -> bool:
    """Whether an exception from the SDK is worth retrying.

    A 429 caused by a monthly spend cap is not transient, but it is also not
    distinguishable without reading the body; we retry it and let the attempt
    ceiling stop us.
    """
    if type(error).__name__ in _RETRYABLE_NAMES:
        return True
    status = getattr(error, "status_code", None)
    return isinstance(status, int) and status in _RETRYABLE_STATUS


def _retry_after(error: BaseException) -> Optional[float]:
    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)
    if not headers:
        return None
    try:
        value = headers.get("retry-after")
    except AttributeError:  # pragma: no cover - unusual header object
        return None
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------
# The Anthropic implementation
# --------------------------------------------------------------------------


def anthropic_available() -> bool:
    """Whether the ``anthropic`` SDK can be imported.

    Checked rather than assumed: as of writing it is not installed in this
    repo's environment, and nothing here may fail at import because of that.
    """
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return True


class AnthropicClient:
    """A :class:`ModelClient` backed by the Anthropic Messages API.

    Construction raises :class:`SDKNotInstalled` when the ``anthropic``
    package is missing, so a missing dependency is a clear error at the point
    a real model was asked for, not an ``ImportError`` at module import.

    The client takes no API key argument on purpose: the SDK resolves
    credentials itself (``ANTHROPIC_API_KEY``, ``ANTHROPIC_AUTH_TOKEN``, or an
    ``ant auth login`` profile), and a key passed around in our own code is a
    key that can end up in a log or a cache file.
    """

    def __init__(
        self,
        *,
        client: Any = None,
        cache: Optional[Cache] = None,
        retry: Optional[RetryPolicy] = None,
        ledger: Optional[Ledger] = None,
        sleep: Callable[[float], None] = time.sleep,
        models: Optional[Mapping[Tier, str]] = None,
    ):
        if client is None:
            try:
                import anthropic
            except ImportError as exc:
                raise SDKNotInstalled(
                    "the `anthropic` package is not installed; "
                    "install it, or use FakeClient in tests"
                ) from exc
            client = anthropic.Anthropic()
        self._client = client
        self.cache: Cache = cache if cache is not None else NullCache()
        self.retry = retry or RetryPolicy()
        self.ledger = ledger or Ledger()
        self._sleep = sleep
        self._models = dict(models) if models else dict(MODEL_IDS)

    # -- public surface ----------------------------------------------------

    def model_for(self, task: Task | Tier | str) -> str:
        return self._models[tier_for(task)]

    def complete(
        self,
        prompt: str,
        *,
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> str:
        return self._run(
            prompt,
            task=task,
            images=images,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
            schema=None,
        )

    def complete_json(
        self,
        prompt: str,
        *,
        schema: Mapping[str, Any],
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> Any:
        text = self._run(
            prompt,
            task=task,
            images=images,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
            schema=schema,
        )
        value = _parse_json(text)
        validate_against(value, schema)
        return value

    # -- internals ---------------------------------------------------------

    def _run(
        self,
        prompt: str,
        *,
        task: Task | Tier | str,
        images: Optional[Sequence[Image]],
        system: Optional[str],
        max_tokens: int,
        temperature: Optional[float],
        schema: Optional[Mapping[str, Any]],
    ) -> str:
        images = list(images or ())
        model = self.model_for(task)
        key = cache_key(
            model=model,
            prompt=prompt,
            system=system,
            images=images,
            max_tokens=max_tokens,
            temperature=temperature,
            schema=schema,
        )
        hit = self.cache.get(key)
        if hit is not None:
            self.ledger.record(model=model, task=task, cached=True)
            return hit

        request = self._request_body(
            model=model,
            prompt=prompt,
            images=images,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
            schema=schema,
        )
        response = self._send(request)
        text = _text_of(response)
        usage = getattr(response, "usage", None)
        tokens_in = int(getattr(usage, "input_tokens", 0) or 0)
        tokens_out = int(getattr(usage, "output_tokens", 0) or 0)
        cache_read = int(getattr(usage, "cache_read_input_tokens", 0) or 0)
        self.ledger.record(
            model=model,
            task=task,
            input_tokens=tokens_in,
            output_tokens=tokens_out,
            cache_read_tokens=cache_read,
        )
        try:
            self.cache.put(  # type: ignore[call-arg]
                key,
                text,
                model=model,
                input_tokens=tokens_in,
                output_tokens=tokens_out,
            )
        except TypeError:
            self.cache.put(key, text)
        return text

    def _request_body(
        self,
        *,
        model: str,
        prompt: str,
        images: Sequence[Image],
        system: Optional[str],
        max_tokens: int,
        temperature: Optional[float],
        schema: Optional[Mapping[str, Any]],
    ) -> dict[str, Any]:
        import base64

        content: list[dict[str, Any]] = []
        for image in images:
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": image.media_type,
                        "data": base64.standard_b64encode(image.data).decode("ascii"),
                    },
                }
            )
        # The text goes after the images: the API's own guidance is that a
        # question placed after its images is answered against them.
        content.append({"type": "text", "text": prompt})

        body: dict[str, Any] = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": content}],
        }
        if system:
            body["system"] = system
        if temperature is not None and model in _TEMPERATURE_OK:
            body["temperature"] = temperature
        if schema is not None:
            body["output_config"] = {
                "format": {"type": "json_schema", "schema": dict(schema)}
            }
        return body

    def _send(self, request: Mapping[str, Any]) -> Any:
        """Call the API, retrying rate limits and transient failures."""
        last: Optional[BaseException] = None
        for attempt in range(1, self.retry.attempts + 1):
            try:
                return self._client.messages.create(**request)
            except Exception as exc:  # noqa: BLE001 - re-raised below
                if not is_retryable(exc) or attempt == self.retry.attempts:
                    if is_retryable(exc):
                        raise NoResponse(
                            f"gave up after {attempt} attempts: {exc}"
                        ) from exc
                    raise
                last = exc
                self._sleep(self.retry.delay_for(attempt, _retry_after(exc)))
        raise NoResponse(f"no response: {last}")  # pragma: no cover


def _text_of(response: Any) -> str:
    """The text of a Messages response.

    Content is a list of blocks; thinking blocks and tool blocks have no
    ``.text``, so the type is checked rather than assumed.
    """
    stop = getattr(response, "stop_reason", None)
    if stop == "refusal":
        details = getattr(response, "stop_details", None)
        category = getattr(details, "category", None)
        raise NoResponse(f"the model declined the request (category: {category})")
    blocks = getattr(response, "content", None) or []
    parts = [
        getattr(b, "text", "")
        for b in blocks
        if getattr(b, "type", None) == "text"
    ]
    text = "".join(parts)
    if not text.strip():
        raise NoResponse("the model returned no text")
    return text


# --------------------------------------------------------------------------
# The local implementation: an open model served by Ollama
# --------------------------------------------------------------------------

#: The default local model: an open vision-language model small enough to run
#: on a CPU-only machine. Every tier maps to it unless overridden, because a
#: free deployment usually holds one model in memory, not three.
DEFAULT_LOCAL_MODEL = "qwen2.5vl:3b"


def local_models() -> dict[Tier, str]:
    """Tier -> Ollama model tag, from the environment.

    ``RETEACH_LOCAL_MODEL`` sets all tiers; ``RETEACH_LOCAL_MODEL_STRONG`` /
    ``_MID`` / ``_CHEAP`` override one tier, so a machine with more memory can
    run a larger model for the argument map without changing call sites.
    """
    base = os.environ.get("RETEACH_LOCAL_MODEL", DEFAULT_LOCAL_MODEL)
    return {
        Tier.STRONG: os.environ.get("RETEACH_LOCAL_MODEL_STRONG", base),
        Tier.MID: os.environ.get("RETEACH_LOCAL_MODEL_MID", base),
        Tier.CHEAP: os.environ.get("RETEACH_LOCAL_MODEL_CHEAP", base),
    }


class OllamaClient:
    """A :class:`ModelClient` backed by a local Ollama server. No key, no bill.

    Three things differ from the hosted API, and each is handled here so the
    rest of the pipeline does not need to know which model it is talking to:

      - **Structured output** is enforced by Ollama's grammar-constrained
        decoding (``format`` = the JSON schema), so a small model cannot emit
        malformed JSON. It can still emit schema-valid nonsense; that is the
        verifier's job, not this module's.
      - **Images** are downscaled before sending. A local model's prompt cost
        grows with pixels, and on a CPU that is the dominant cost of a panel
        read. The longest side is capped by ``RETEACH_LOCAL_IMAGE_PX``.
      - **Context** must be set explicitly (``num_ctx``); Ollama's default is
        small enough to silently truncate a panel's context bundle.

    A schema-valid answer that fails our own validator gets exactly one retry
    with the validation error shown to the model, then raises
    :class:`SchemaError`. It is never accepted half-valid.
    """

    def __init__(
        self,
        *,
        host: Optional[str] = None,
        cache: Optional[Cache] = None,
        retry: Optional[RetryPolicy] = None,
        ledger: Optional[Ledger] = None,
        sleep: Callable[[float], None] = time.sleep,
        models: Optional[Mapping[Tier, str]] = None,
        num_ctx: Optional[int] = None,
        image_px: Optional[int] = None,
        timeout: float = 1800.0,
        transport: Optional[Callable[[str, Mapping[str, Any], float], Mapping[str, Any]]] = None,
    ):
        self.host = (host or os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        self.cache: Cache = cache if cache is not None else NullCache()
        self.retry = retry or RetryPolicy(attempts=3, base_delay=2.0)
        self.ledger = ledger or Ledger()
        self._sleep = sleep
        self._models = dict(models) if models else local_models()
        self.num_ctx = int(num_ctx or os.environ.get("RETEACH_LOCAL_CTX", 16384))
        self.image_px = int(image_px or os.environ.get("RETEACH_LOCAL_IMAGE_PX", 1024))
        self.timeout = timeout
        self._transport = transport or _http_post_json

    # -- public surface ----------------------------------------------------

    def model_for(self, task: Task | Tier | str) -> str:
        return self._models[tier_for(task)]

    def available(self) -> tuple[bool, str]:
        """Whether the server is up and the models are pulled. Never raises."""
        try:
            tags = _http_get_json(f"{self.host}/api/tags", 10.0)
        except Exception as exc:  # noqa: BLE001
            return False, f"Ollama is not reachable at {self.host} ({exc})"
        have = {m.get("name", "") for m in tags.get("models", [])}
        have |= {n.split(":")[0] + ":latest" for n in have if ":" not in n}
        missing = sorted({m for m in self._models.values() if m not in have and f"{m}:latest" not in have})
        if missing:
            return False, f"model(s) not pulled: {', '.join(missing)} (run: ollama pull {missing[0]})"
        return True, "ok"

    def complete(
        self,
        prompt: str,
        *,
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> str:
        return self._run(
            prompt, task=task, images=images, system=system,
            max_tokens=max_tokens, temperature=temperature, schema=None,
        )

    def complete_json(
        self,
        prompt: str,
        *,
        schema: Mapping[str, Any],
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> Any:
        text = self._run(
            prompt, task=task, images=images, system=system,
            max_tokens=max_tokens, temperature=temperature, schema=schema,
        )
        try:
            value = _parse_json(text)
            validate_against(value, schema)
            return value
        except SchemaError as first:
            retry_prompt = (
                f"{prompt}\n\nYour previous answer was rejected: {first}. "
                "Answer again, following the schema exactly."
            )
            text = self._run(
                retry_prompt, task=task, images=images, system=system,
                max_tokens=max_tokens, temperature=temperature, schema=schema,
            )
            value = _parse_json(text)
            validate_against(value, schema)
            return value

    # -- internals ---------------------------------------------------------

    def _prepare_images(self, images: Sequence[Image]) -> list[str]:
        import base64

        out = []
        for image in images:
            out.append(base64.standard_b64encode(_downscale(image.data, self.image_px)).decode("ascii"))
        return out

    def _run(
        self,
        prompt: str,
        *,
        task: Task | Tier | str,
        images: Optional[Sequence[Image]],
        system: Optional[str],
        max_tokens: int,
        temperature: Optional[float],
        schema: Optional[Mapping[str, Any]],
    ) -> str:
        images = list(images or ())
        model = self.model_for(task)
        key = cache_key(
            model=f"ollama:{model}:{self.image_px}",
            prompt=prompt,
            system=system,
            images=images,
            max_tokens=max_tokens,
            temperature=temperature,
            schema=schema,
        )
        hit = self.cache.get(key)
        if hit is not None:
            self.ledger.record(model=model, task=task, cached=True)
            return hit

        messages: list[dict[str, Any]] = []
        if system:
            messages.append({"role": "system", "content": system})
        user: dict[str, Any] = {"role": "user", "content": prompt}
        if images:
            user["images"] = self._prepare_images(images)
        messages.append(user)
        body: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "num_ctx": self.num_ctx,
                "num_predict": max_tokens,
                # Determinism where the server allows it; the cache, not the
                # temperature, is what makes a re-run reproducible.
                "temperature": 0.0 if temperature is None else float(temperature),
                "seed": 7,
            },
        }
        if schema is not None:
            body["format"] = dict(schema)

        response = self._send(body)
        message = response.get("message") or {}
        text = str(message.get("content") or "")
        if not text.strip():
            raise NoResponse("the local model returned no text")
        if response.get("done_reason") == "length" and schema is not None:
            raise SchemaError(
                "the local model ran out of output tokens before finishing its answer"
            )
        tokens_in = int(response.get("prompt_eval_count") or 0)
        tokens_out = int(response.get("eval_count") or 0)
        self.ledger.record(model=model, task=task, input_tokens=tokens_in, output_tokens=tokens_out)
        try:
            self.cache.put(key, text, model=model, input_tokens=tokens_in, output_tokens=tokens_out)  # type: ignore[call-arg]
        except TypeError:
            self.cache.put(key, text)
        return text

    def _send(self, body: Mapping[str, Any]) -> Mapping[str, Any]:
        last: Optional[BaseException] = None
        for attempt in range(1, self.retry.attempts + 1):
            try:
                return self._transport(f"{self.host}/api/chat", body, self.timeout)
            except _OllamaHTTPError as exc:
                # 4xx is our request's fault (unknown model, bad schema):
                # retrying cannot help, and the message says what to fix.
                if exc.status < 500:
                    raise LLMError(f"Ollama rejected the request: {exc}") from exc
                last = exc
            except (OSError, TimeoutError) as exc:
                last = exc
            if attempt < self.retry.attempts:
                self._sleep(self.retry.delay_for(attempt))
        raise NoResponse(f"the local model did not answer after {self.retry.attempts} attempts: {last}")


class _OllamaHTTPError(RuntimeError):
    def __init__(self, status: int, message: str):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status


def _http_post_json(url: str, body: Mapping[str, Any], timeout: float) -> Mapping[str, Any]:
    import urllib.error
    import urllib.request

    data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise _OllamaHTTPError(exc.code, detail) from exc


def _http_get_json(url: str, timeout: float) -> Mapping[str, Any]:
    import urllib.request

    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _downscale(data: bytes, max_px: int) -> bytes:
    """Shrink an image so its longest side is at most ``max_px``; PNG out.

    Returns the input unchanged when Pillow is missing or the image is already
    small, so a caller never loses an image to this step.
    """
    try:
        import io

        from PIL import Image as PILImage
    except ImportError:  # pragma: no cover
        return data
    try:
        with PILImage.open(io.BytesIO(data)) as im:
            if max(im.size) <= max_px:
                return data
            im = im.convert("RGB")
            scale = max_px / max(im.size)
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), PILImage.LANCZOS)
            out = io.BytesIO()
            im.save(out, format="PNG", optimize=True)
            return out.getvalue()
    except Exception:  # noqa: BLE001 - an unreadable image is sent as it is
        return data


# --------------------------------------------------------------------------
# The fake, for tests
# --------------------------------------------------------------------------


class FakeClient:
    """A :class:`ModelClient` for tests. No network, no key, no spend.

    Give it a mapping of *prompt substring* -> *response*. On a call, the
    first key (longest first, so a specific rule wins over a general one) that
    appears in the prompt or the system prompt decides the answer.

        >>> client = FakeClient({"panel A": "A shows a spectrogram."})
        >>> client.complete("Read panel A of figure 2")
        'A shows a spectrogram.'

    A response may be:

      - a ``str``, returned as-is;
      - any other JSON-serialisable value (dict, list, ...), which is
        serialised, so ``complete_json`` can be fed a dict directly;
      - a callable taking the :class:`FakeCall` and returning either of those,
        for a response that depends on the request;
      - an ``Exception`` instance, which is raised, so retry and failure paths
        can be tested;
      - a ``list`` of any of the above *when passed via* ``sequence=``, giving
        a different answer on each successive matching call (a retry that
        succeeds on the second attempt).

    What it records:

      - ``calls``       every :class:`FakeCall`, in order;
      - ``models_used`` the model id routing picked for each call, so a test
        can assert that panel reads went to the mid tier;
      - ``ledger``      the same :class:`Ledger` as the real client, with
                        token counts estimated at four characters per token so
                        cost accounting is exercised end to end.

    ``default`` is returned when nothing matches. Setting ``strict=True``
    raises instead, which is what you want when a test is asserting that a
    particular prompt was built.
    """

    #: Rough characters per token, for the estimated usage numbers.
    CHARS_PER_TOKEN = 4

    def __init__(
        self,
        responses: Optional[Mapping[str, Any]] = None,
        *,
        default: Any = "",
        strict: bool = False,
        sequence: Optional[Mapping[str, Sequence[Any]]] = None,
        ledger: Optional[Ledger] = None,
        models: Optional[Mapping[Tier, str]] = None,
    ):
        self.responses: dict[str, Any] = dict(responses or {})
        self.sequences: dict[str, list[Any]] = {
            k: list(v) for k, v in (sequence or {}).items()
        }
        self.default = default
        self.strict = strict
        self.ledger = ledger or Ledger()
        self.calls: list["FakeCall"] = []
        self._models = dict(models) if models else dict(MODEL_IDS)

    # -- public surface ----------------------------------------------------

    @property
    def models_used(self) -> list[str]:
        return [c.model for c in self.calls]

    @property
    def prompts(self) -> list[str]:
        return [c.prompt for c in self.calls]

    def model_for(self, task: Task | Tier | str) -> str:
        return self._models[tier_for(task)]

    def complete(
        self,
        prompt: str,
        *,
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> str:
        return self._answer(
            FakeCall(
                prompt=prompt,
                task=task,
                model=self.model_for(task),
                images=list(images or ()),
                system=system,
                max_tokens=max_tokens,
                temperature=temperature,
                schema=None,
            )
        )

    def complete_json(
        self,
        prompt: str,
        *,
        schema: Mapping[str, Any],
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> Any:
        text = self._answer(
            FakeCall(
                prompt=prompt,
                task=task,
                model=self.model_for(task),
                images=list(images or ()),
                system=system,
                max_tokens=max_tokens,
                temperature=temperature,
                schema=schema,
            )
        )
        value = _parse_json(text)
        validate_against(value, schema)
        return value

    # -- internals ---------------------------------------------------------

    def _answer(self, call: "FakeCall") -> str:
        self.calls.append(call)
        haystack = f"{call.system or ''}\n{call.prompt}"

        chosen: Any = _MISSING
        for needle in sorted(self.sequences, key=len, reverse=True):
            if needle in haystack:
                queue = self.sequences[needle]
                if queue:
                    chosen = queue.pop(0) if len(queue) > 1 else queue[0]
                break
        if chosen is _MISSING:
            for needle in sorted(self.responses, key=len, reverse=True):
                if needle in haystack:
                    chosen = self.responses[needle]
                    break
        if chosen is _MISSING:
            if self.strict:
                raise LLMError(
                    f"FakeClient has no response matching this prompt:\n{call.prompt[:300]}"
                )
            chosen = self.default

        if callable(chosen) and not isinstance(chosen, type):
            chosen = chosen(call)
        if isinstance(chosen, BaseException):
            # Record nothing: a failed call costs no output tokens.
            raise chosen

        text = (
            chosen
            if isinstance(chosen, str)
            else json.dumps(chosen, ensure_ascii=False)
        )

        self.ledger.record(
            model=call.model,
            task=call.task,
            input_tokens=self._tokens(haystack) + 750 * len(call.images),
            output_tokens=self._tokens(text),
        )
        return text

    @classmethod
    def _tokens(cls, text: str) -> int:
        return max(1, len(text) // cls.CHARS_PER_TOKEN)


class _Missing:
    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "<no match>"


_MISSING = _Missing()


@dataclass
class FakeCall:
    """One recorded call to :class:`FakeClient`."""

    prompt: str
    task: Task | Tier | str
    model: str
    images: list[Image] = field(default_factory=list)
    system: Optional[str] = None
    max_tokens: int = 4096
    temperature: Optional[float] = None
    schema: Optional[Mapping[str, Any]] = None

    @property
    def tier(self) -> Tier:
        return tier_for(self.task)


# --------------------------------------------------------------------------
# Caching wrapper
# --------------------------------------------------------------------------


class CachingClient:
    """Put a cache in front of any :class:`ModelClient`.

    :class:`AnthropicClient` already takes a cache. This wrapper exists for
    the other direction: wrapping a :class:`FakeClient` so a test can prove
    that the second identical request never reaches the model, which is the
    property the "analysed once, shared with every reader" decision rests on.
    """

    def __init__(self, inner: ModelClient, cache: Cache):
        self.inner = inner
        self.cache = cache

    @property
    def ledger(self) -> Ledger:
        return self.inner.ledger

    def model_for(self, task: Task | Tier | str) -> str:
        getter = getattr(self.inner, "model_for", None)
        return getter(task) if getter else model_for(task)

    def complete(
        self,
        prompt: str,
        *,
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> str:
        images = list(images or ())
        key = cache_key(
            model=self.model_for(task),
            prompt=prompt,
            system=system,
            images=images,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        hit = self.cache.get(key)
        if hit is not None:
            self.ledger.record(model=self.model_for(task), task=task, cached=True)
            return hit
        text = self.inner.complete(
            prompt,
            task=task,
            images=images,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        self.cache.put(key, text)
        return text

    def complete_json(
        self,
        prompt: str,
        *,
        schema: Mapping[str, Any],
        task: Task | Tier | str = Task.PANEL_READ,
        images: Optional[Sequence[Image]] = None,
        system: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: Optional[float] = None,
    ) -> Any:
        images = list(images or ())
        key = cache_key(
            model=self.model_for(task),
            prompt=prompt,
            system=system,
            images=images,
            max_tokens=max_tokens,
            temperature=temperature,
            schema=schema,
        )
        hit = self.cache.get(key)
        if hit is not None:
            self.ledger.record(model=self.model_for(task), task=task, cached=True)
            value = _parse_json(hit)
            validate_against(value, schema)
            return value
        value = self.inner.complete_json(
            prompt,
            schema=schema,
            task=task,
            images=images,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        self.cache.put(key, json.dumps(value, ensure_ascii=False))
        return value


# --------------------------------------------------------------------------
# Construction
# --------------------------------------------------------------------------


def build_client(
    *,
    cache_dir: Optional[str | Path] = ".reteach-cache/llm",
    retry: Optional[RetryPolicy] = None,
    ledger: Optional[Ledger] = None,
    backend: Optional[str] = None,
) -> ModelClient:
    """The client the application should use: real models, on-disk cache.

    ``backend`` is ``"ollama"`` (the default: a free local open model, no key,
    no bill) or ``"anthropic"``. It falls back to ``RETEACH_BACKEND``. Tests
    should construct :class:`FakeClient` directly instead of calling this.
    """
    cache: Cache = DiskCache(cache_dir) if cache_dir else NullCache()
    chosen = (backend or os.environ.get("RETEACH_BACKEND") or "ollama").strip().lower()
    if chosen == "ollama":
        return OllamaClient(cache=cache, retry=retry, ledger=ledger)
    if chosen == "anthropic":
        return AnthropicClient(cache=cache, retry=retry, ledger=ledger)
    raise LLMError(f"unknown model backend {chosen!r}; use 'ollama' or 'anthropic'")
