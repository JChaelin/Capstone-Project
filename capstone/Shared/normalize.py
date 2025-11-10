from urllib.parse import urlparse, urlunparse

def normalize_url(url: str) -> str:
    try:
        parsed = urlparse(url)
        netloc = parsed.netloc.lower()  # 도메인 소문자화
        normalized = parsed._replace(netloc=netloc)
        return urlunparse(normalized)
    except Exception:
        return url