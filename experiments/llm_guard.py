"""
Guard around the detector's OpenAI client for benchmark runs: throttling, retries and
"an API error is an error, not a prediction".

main.py catches `Exception` around several LLM calls and falls back to a value (the final
detection falls back to category=True). The errors raised here derive from BaseException so
they pass through those handlers without changing main.py or its prompts.
"""

from __future__ import annotations

import json
import random
import re
import time
from types import SimpleNamespace

import openai

# A server asking to wait longer than this is treated as an exhausted daily quota
MAX_WAIT_S = 300.0
# Defaults shared by GuardedLLM and run_benchmark.py (--rpm, --max-retries)
DEFAULT_RPM = 0  # 0 = no limit
DEFAULT_MAX_RETRIES = 5


# Vì sao kế thừa BaseException: main.py bắt `except Exception` quanh các call LLM, riêng bước
# detection trả về category=True. Nếu lỗi API là Exception thường, nó sẽ bị tính thành một dự đoán.
class LLMError(BaseException):
    """The current message cannot be scored."""


class FatalLLMError(LLMError):
    """Every later call would fail too (bad key, unknown model)."""


class QuotaExhausted(LLMError):
    """Daily quota used up, or still rate limited after all retries."""


class TokenBucket:
    """At most `rpm` calls per minute; rpm=0 disables the limit."""

    def __init__(self, rpm, clock=time.monotonic, sleep=time.sleep, capacity=1.0):
        self.rate = rpm / 60.0 if rpm else 0.0
        self.capacity = self.tokens = capacity
        self.clock, self.sleep = clock, sleep
        self.last = clock()

    def acquire(self):
        if not self.rate:
            return
        while True:
            now = self.clock()
            self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
            self.last = now
            if self.tokens >= 1:
                self.tokens -= 1
                return
            self.sleep((1 - self.tokens) / self.rate)


def _error_text(e: Exception) -> str:
    body = getattr(e, "body", None)
    try:
        body = json.dumps(body)
    except (TypeError, ValueError):
        body = str(body)
    return f"{e} {body}"


def retry_delay(e: Exception) -> float | None:
    """Seconds the server asked us to wait (Retry-After header or Gemini retryDelay)."""
    response = getattr(e, "response", None)
    value = response.headers.get("retry-after") if response is not None else None
    if value:
        try:
            return float(value)
        except ValueError:
            pass
    match = re.search(r"retryDelay\W+?([\d.]+)s", _error_text(e))
    return float(match.group(1)) if match else None


def is_daily_quota(e: Exception) -> bool:
    """True if the 429 is a per-day quota, so waiting a few seconds cannot help."""
    return bool(re.search(r"per[ _-]?day|insufficient_quota", _error_text(e), re.IGNORECASE))


class GuardedLLM:
    """Wraps detector.openai_client and counts calls, retries and tokens in `stats`."""

    def __init__(self, rpm=DEFAULT_RPM, max_retries=DEFAULT_MAX_RETRIES, sleep=time.sleep, clock=time.monotonic):
        self.bucket = TokenBucket(rpm, clock=clock, sleep=sleep)
        self.max_retries, self.sleep = max_retries, sleep
        self.stats = {"calls": 0, "retries": 0, "vision_calls": 0, "vision_truncated": 0,
                      "rate_limited": 0,
                      "prompt_tokens": 0, "completion_tokens": 0}

    def attach(self, detector):
        client = detector.openai_client
        # The SDK's own retries would spend quota outside the token bucket
        if hasattr(client, "with_options"):
            client = client.with_options(max_retries=0)
        real = client.chat.completions.create
        detector.openai_client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
            create=lambda **kwargs: self._create(real, kwargs))))

    def _backoff(self, attempt, asked):
        delay = asked if asked is not None else min(2.0 ** (attempt + 1), 60.0)
        return delay + random.uniform(0, 1.0)

    def _create(self, real, kwargs):
        is_vision = isinstance(kwargs["messages"][0]["content"], list)
        for attempt in range(self.max_retries + 1):
            self.bucket.acquire()
            self.stats["calls"] += 1
            try:
                response = real(**kwargs)
            except openai.RateLimitError as e:
                self.stats["rate_limited"] += 1
                asked = retry_delay(e)
                if is_daily_quota(e) or (asked or 0) > MAX_WAIT_S or attempt == self.max_retries:
                    raise QuotaExhausted(f"429: {e}"[:500]) from None
                self._wait(attempt, asked)
            except (openai.AuthenticationError, openai.PermissionDeniedError, openai.NotFoundError) as e:
                raise FatalLLMError(f"{type(e).__name__}: {e}"[:500]) from None
            except (openai.APIConnectionError, openai.InternalServerError) as e:
                if attempt == self.max_retries:
                    raise LLMError(f"{type(e).__name__}: {e}"[:500]) from None
                self._wait(attempt, retry_delay(e))
            except Exception as e:  # e.g. 400: retrying the same request will not help
                raise LLMError(f"{type(e).__name__}: {e}"[:500]) from None
            else:
                choice = response.choices[0]
                finish = getattr(choice, "finish_reason", None)
                usage = getattr(response, "usage", None)
                for key in ("prompt_tokens", "completion_tokens"):
                    self.stats[key] += getattr(usage, key, 0) or 0
                if is_vision:
                    self.stats["vision_calls"] += 1
                    self.stats["vision_truncated"] += finish == "length"
                if not choice.message.content:
                    raise LLMError(f"empty answer (finish_reason={finish}, vision={is_vision})")
                return response

    def _wait(self, attempt, asked):
        self.stats["retries"] += 1
        delay = self._backoff(attempt, asked)
        print(f"[retry] waiting {delay:.1f}s (attempt {attempt + 1}/{self.max_retries})", flush=True)
        self.sleep(delay)
