#!/usr/bin/env python3
import html as html_lib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request


def fetch_and_clean(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        print(f"Error: unsupported URL scheme '{parsed.scheme}' (only http/https allowed).", file=sys.stderr)
        sys.exit(1)

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            raw_html = response.read().decode(charset, errors="ignore")

            # Remove scripts and styles
            raw_html = re.sub(r"<script.*?</script>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
            raw_html = re.sub(r"<style.*?</style>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)

            # Remove HTML tags & unescape all entities
            text = re.sub(r"<[^>]+>", " ", raw_html)
            text = html_lib.unescape(text)
            text = re.sub(r"\s+", " ", text).strip()

            print(text[:4000])
    except Exception as e:
        print(f"Error fetching {url}: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        fetch_and_clean(sys.argv[1])
    else:
        print("Usage: python3 read_web.py <url>", file=sys.stderr)
        sys.exit(1)
