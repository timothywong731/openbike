import time

import requests

RETRY_STATUS = {429, 502, 503, 504}
HEADERS = {"User-Agent": "OpenBike-worldbuild/0.1"}


def request(method, url, attempts=5, **kw) -> requests.Response:
    """Retry 429/502/503/504 and connection errors (honouring Retry-After, else linear backoff); other errors raise at once."""
    timeout = kw.pop("timeout", 240)
    for i in range(attempts):
        wait = 10.0 * (i + 1)
        try:
            r = requests.request(method, url, headers=HEADERS, timeout=timeout, **kw)
            if r.status_code not in RETRY_STATUS:
                r.raise_for_status()
                return r
            ra = r.headers.get("Retry-After", "")
            wait = float(ra) if ra.replace(".", "", 1).isdigit() else wait
            err = requests.HTTPError(f"{r.status_code} for {url}", response=r)
        except (requests.ConnectionError, requests.Timeout) as e:
            err = e
        if i == attempts - 1:
            raise err
        time.sleep(wait)
