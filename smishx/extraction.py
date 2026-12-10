"""Deterministic extraction only. Extracted URLs are NEVER fetched here."""
import re
from urllib.parse import urlsplit

URL_RE = re.compile(
    r"(?:https?://[^\s<>\"']+|www\.[^\s<>\"']+|"
    r"(?<![\w@.])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+"
    r"(?:com|net|org|io|co|vn|info|biz|me|ly|app|xyz|site|online|us|uk|in|ai|top|shop|cc|tv)"
    r"\b(?:/[^\s<>\"']*)?)", re.I)
BRANDS = ("USPS", "US POSTAL", "Netflix", "Mint Mobile", "Amazon", "Apple", "Google",
          "Microsoft", "PayPal", "DHL", "FedEx", "Vietcombank", "BIDV", "Viettel", "VNPost")


def extract(text):
    urls = list(dict.fromkeys(m.group(0).rstrip(".,;:!?)]}") for m in URL_RE.finditer(text)))
    brands = [b for b in BRANDS if re.search(r"(?<!\w)" + re.escape(b) + r"(?!\w)", text, re.I)]
    return {"urls": urls, "brands": brands}


def url_key(url):
    """Keep scheme/path/query distinctions; fragments are not sent to a server."""
    value = url.strip()
    parts = urlsplit(value if "://" in value else "http://" + value)
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        raise ValueError("invalid snapshot URL key")
    return parts._replace(scheme=parts.scheme.lower(), netloc=parts.netloc.lower(), fragment="").geturl()
