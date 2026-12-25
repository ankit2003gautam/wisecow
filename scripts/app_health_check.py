#!/usr/bin/env python3
"""Application health checker: prints UP or DOWN based on the HTTP status code."""
import ssl
import sys
import urllib.error
import urllib.request

URL = sys.argv[1] if len(sys.argv) > 1 else "https://wisecow.localhost"
TIMEOUT = 5

# Our certificate is self-signed, so skip verification (demo only)
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


def check(url):
    """Return (is_up, detail)."""
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT, context=ctx) as resp:
            code = resp.status
    except urllib.error.HTTPError as e:
        # The server answered, but with a 4xx or 5xx status
        code = e.code
    except (urllib.error.URLError, TimeoutError) as e:
        # No answer at all: connection refused, DNS failure, timeout
        return False, f"no response ({e})"
    is_up = 200 <= code < 300
    return is_up, f"HTTP {code}"


def main():
    up, detail = check(URL)
    print(f"{URL} is {'UP' if up else 'DOWN'} - {detail}")
    sys.exit(0 if up else 1)


main()
