"""Explicit egress policy: provider endpoints only; no SMS retrieval implementation."""
from urllib.parse import urlsplit

from worker.netguard import BlockedURL, validate_url


def provider_url(provider, base_url):
    p = urlsplit(base_url)
    if p.username or p.password or p.query or p.fragment:
        raise ValueError("invalid provider endpoint")
    if provider == "groq":
        if (p.scheme, p.hostname, p.port, p.path.rstrip("/")) != (
                "https", "api.groq.com", None, "/openai/v1"):
            raise ValueError("Groq endpoint must be the trusted api.groq.com endpoint")
    elif provider == "ollama":
        if p.scheme != "http" or p.hostname not in ("127.0.0.1", "::1") or p.path.rstrip("/") != "/v1":
            raise ValueError("Ollama endpoint must be a literal loopback address /v1")
        if not p.port:
            raise ValueError("explicit Ollama port required")
    else:
        raise ValueError("unsupported provider")
    return base_url.rstrip("/")


def check_provider_dns(provider, base_url):
    if provider == "groq":
        validate_url(base_url)  # retain Python SSRF policy, including non-public DNS rejection


def require_live_opt_in():
    import os
    if os.getenv("SMISHX_ALLOW_LIVE_RETRIEVAL") != "I_UNDERSTAND_AND_HAVE_NETWORK_ISOLATION":
        raise RuntimeError("Live SMS retrieval is disabled. Use approved frozen snapshots; see docs/SECURITY.md.")
