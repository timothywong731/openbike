import pytest
import requests

from worldbuild import net


class R:
    def __init__(self, code, headers=None):
        self.status_code, self.headers, self.content = code, headers or {}, b"ok"

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code), response=self)


def _patch(monkeypatch, codes):
    calls, sleeps = [], []
    seq = iter(codes)
    monkeypatch.setattr(net.requests, "request", lambda *a, **k: (calls.append(1), next(seq))[1])
    monkeypatch.setattr(net.time, "sleep", sleeps.append)
    return calls, sleeps


def test_retries_429_honouring_retry_after(monkeypatch):
    calls, sleeps = _patch(monkeypatch, [R(429, {"Retry-After": "7"}), R(503), R(200)])
    assert net.request("GET", "u").status_code == 200
    assert len(calls) == 3 and sleeps == [7.0, 20.0]


def test_fails_fast_on_404(monkeypatch):
    calls, sleeps = _patch(monkeypatch, [R(404), R(200)])
    with pytest.raises(requests.HTTPError):
        net.request("GET", "u")
    assert len(calls) == 1 and not sleeps


def test_gives_up_after_attempts(monkeypatch):
    calls, _ = _patch(monkeypatch, [R(502)] * 5)
    with pytest.raises(requests.HTTPError):
        net.request("GET", "u")
    assert len(calls) == 5
