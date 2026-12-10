"""OpenAI-compatible protocol via bounded httpx, without SDK-specific defaults.

Only constructor-selected trusted endpoints receive requests. No endpoint is derived
from SMS, snapshots or model output. Retries and completions share one hard call cap.
"""
import json
import os
import time
from dataclasses import asdict, dataclass, field

import httpx

from smishx.security import BlockedURL, check_provider_dns, provider_url


class ProviderError(RuntimeError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


@dataclass
class ProviderConfig:
    provider: str = "ollama"
    model: str = "qwen3.5:4b"
    base_url: str = "http://127.0.0.1:11434/v1"
    api_key: str = field(default="", repr=False)
    timeout: float = 90
    max_calls: int = 24
    max_output_tokens: int = 1024
    max_retries: int = 1
    temperature: float = 0.7
    top_p: float = 0.8
    presence_penalty: float = 1.5
    decoding_version: str = "shared-sampling-v2"
    seed: int = 42
    context_length: int = 8192
    reasoning_effort: str = "low"
    json_mode: bool = True
    max_total_tokens: int = 60000

    def __post_init__(self):
        self.base_url = provider_url(self.provider, self.base_url)
        if not self.model or not (0 < self.max_calls <= 10000) or not (1 <= self.max_output_tokens <= 4096):
            raise ValueError("invalid call/token budget")
        if not (0 <= self.max_retries <= 2) or not (0 < self.timeout <= 300):
            raise ValueError("invalid retry/timeout limit")
        if self.max_total_tokens < self.max_output_tokens or not 1024 <= self.context_length <= 32768:
            raise ValueError("invalid total/context budget")

    @classmethod
    def from_env(cls, provider=None, **overrides):
        p = provider or os.getenv("LLM_PROVIDER", "ollama")
        values = dict(provider=p,
                      model=os.getenv("MODEL_GROQ", "openai/gpt-oss-20b") if p == "groq" else os.getenv("MODEL_OLLAMA", "qwen3.5:4b"),
                      base_url="https://api.groq.com/openai/v1" if p == "groq" else os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1"),
                      api_key=os.getenv("GROQ_API_KEY", "") if p == "groq" else "",
                      timeout=float(os.getenv("LLM_TIMEOUT", "90")), max_calls=int(os.getenv("MAX_CALLS", "24")),
                      max_output_tokens=int(os.getenv("MAX_OUTPUT_TOKENS", "1024")),
                      temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
                      top_p=float(os.getenv("LLM_TOP_P", "0.8")),
                      max_total_tokens=int(os.getenv("MAX_TOTAL_TOKENS", "60000")))
        values.update(overrides)
        return cls(**values)

    def public(self):
        value = asdict(self)
        value.pop("api_key")
        return value


class LLMAdapter:
    def __init__(self, config, transport=None):
        self.config = config
        self.calls = 0
        self.tokens = 0
        self.events = []
        self.runtime = {}
        self.on_reserve = None
        self._client = httpx.Client(timeout=config.timeout, follow_redirects=False, trust_env=False, transport=transport)

    def close(self):
        self._client.close()

    def _request(self, method, path, payload=None):
        c = self.config
        if c.provider == "groq" and (not c.api_key or c.api_key.startswith("your_")):
            raise ProviderError("MISSING_GROQ_API_KEY")
        try:
            check_provider_dns(c.provider, c.base_url)
        except (BlockedURL,OSError):
            raise ProviderError('PROVIDER_DNS_BLOCKED') from None
        headers = {"Content-Type": "application/json"}
        if c.provider == "groq":
            headers["Authorization"] = "Bearer " + c.api_key
        try:
            with self._client.stream(method, c.base_url + path, json=payload, headers=headers) as response:
                if response.status_code >= 300:
                    raise ProviderError(f"HTTP_{response.status_code}")
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > 512 * 1024:
                        raise ProviderError("RESPONSE_TOO_LARGE")
                return json.loads(raw)
        except ProviderError:
            raise
        except httpx.TimeoutException:
            raise ProviderError("TIMEOUT") from None
        except (httpx.HTTPError, OSError):
            raise ProviderError("CONNECTION_ERROR") from None
        except (ValueError, TypeError):
            raise ProviderError("INVALID_PROVIDER_JSON") from None

    def health(self):
        data = self._request("GET", "/models")
        rows = data.get("data", [])
        found = next((r for r in rows if r.get("id") == self.config.model), None)
        if found is None:
            raise ProviderError("MODEL_NOT_AVAILABLE")
        self.runtime = {"model_record": {k: found[k] for k in ("id", "created", "owned_by") if k in found},
                        "response_support": "NOT_PROBED"}
        if self.config.provider == "ollama":
            # These endpoints are on the same trusted literal loopback service.
            origin = self.config.base_url.rsplit("/v1", 1)[0]
            try:
                tags = self._client.get(origin + "/api/tags").json()
                entry = next((r for r in tags.get("models", []) if r.get("name") == self.config.model), {})
                version = self._client.get(origin + "/api/version").json().get("version")
                self.runtime.update(model_digest=entry.get("digest"), ollama_version=version)
                ps=self._client.get(origin+'/api/ps').json()
                loaded=next((r for r in ps.get('models',[]) if r.get('name')==self.config.model),{})
                self.runtime['effective_context_length_observed']=loaded.get('context_length')
                self.runtime['model_size_vram_observed']=loaded.get('size_vram')
            except (httpx.HTTPError, ValueError):
                self.runtime["runtime_metadata"] = "unavailable"
        return self.runtime

    def complete(self, messages, *, stage, schema=None):
        c = self.config
        # Conservative input reservation: UTF-8 bytes upper-bound typical tokenizer counts.
        reservation = len(json.dumps({'messages':messages,'schema':schema}, ensure_ascii=False).encode("utf-8")) + c.max_output_tokens
        if reservation > c.context_length * 4:
            raise ProviderError("INPUT_TOO_LARGE")
        for attempt in range(c.max_retries + 1):
            if self.calls >= c.max_calls or self.tokens + reservation > c.max_total_tokens:
                raise ProviderError("BUDGET_EXHAUSTED")
            self.calls += 1
            self.tokens += reservation  # no refunds for failed/unknown-billing attempts
            if self.on_reserve is not None:
                try:
                    self.on_reserve(self.calls,self.tokens)
                except OSError:
                    raise ProviderError('BUDGET_LEDGER_ERROR') from None
            payload = dict(model=c.model, messages=messages, temperature=c.temperature, top_p=c.top_p,
                           max_tokens=c.max_output_tokens, seed=c.seed, presence_penalty=c.presence_penalty)
            if c.json_mode:
                payload["response_format"] = ({"type":"json_schema","json_schema":{
                    "name":stage,"strict":True,"schema":schema}} if schema is not None else {"type":"json_object"})
            if c.provider == "groq":
                payload["reasoning_effort"] = c.reasoning_effort
                payload["include_reasoning"] = False
            else:
                payload["reasoning_effort"] = "none"
            start = time.perf_counter()
            event = {"stage": stage, "attempt": attempt, "status": "error"}
            try:
                r = self._request("POST", "/chat/completions", payload)
                choice = r["choices"][0]
                if choice.get("finish_reason") != "stop":
                    raise ProviderError("INCOMPLETE_OUTPUT")
                text = choice["message"]["content"]
                if not isinstance(text, str) or not text.strip():
                    raise ProviderError("EMPTY_OUTPUT")
                event.update(status="ok", usage=r.get("usage", {}))
                self.runtime["response_support"] = ("json_schema_request_accepted" if schema is not None else "chat_completions_json_observed") if c.json_mode else "chat_completions_observed"
                return text
            except (KeyError, IndexError, TypeError):
                raise ProviderError("INVALID_PROVIDER_RESPONSE") from None
            except ProviderError as exc:
                event["error_type"] = exc.code
                if attempt >= c.max_retries or exc.code not in ("HTTP_429", "HTTP_500", "HTTP_502", "HTTP_503", "TIMEOUT", "CONNECTION_ERROR"):
                    raise
                time.sleep(min(2 ** attempt, 2))
            finally:
                event["latency_ms"] = round((time.perf_counter() - start) * 1000, 3)
                self.events.append(event)
