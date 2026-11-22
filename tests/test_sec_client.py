import json

import pytest

from edgar_engine import config
from edgar_engine.sec_client import RateLimiter, SECClient
from edgar_engine.tickers import format_cik, lookup, parse_company_tickers

FAKE_UA = "Test Agent test@example.com"


class FakeClock:
    def __init__(self):
        self.t = 0.0
        self.slept = []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


def test_rate_limiter_spaces_requests():
    clock = FakeClock()
    lim = RateLimiter(8, clock=clock, sleep=clock.sleep)  # 0.125 s apart
    lim.wait()
    clock.t += 0.05
    lim.wait()
    assert clock.slept == [pytest.approx(0.075)]


def test_rate_limiter_rejects_above_sec_cap():
    with pytest.raises(ValueError):
        RateLimiter(11)


class FakeResponse:
    def __init__(self, status, payload):
        self.status_code, self._payload = status, payload

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class FakeSession:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def get(self, url, headers, timeout):
        self.calls.append((url, headers))
        return self.responses.pop(0)


def make_client(tmp_path, responses):
    clock = FakeClock()
    session = FakeSession(responses)
    client = SECClient(FAKE_UA, raw_dir=tmp_path, session=session,
                       limiter=RateLimiter(8, clock=clock, sleep=clock.sleep), sleep=clock.sleep)
    return client, session, clock


def test_fetch_sends_user_agent_caches_and_reuses(tmp_path):
    client, session, _ = make_client(tmp_path, [FakeResponse(200, {"facts": {}})])
    assert client.company_facts(320193) == {"facts": {}}
    url, headers = session.calls[0]
    assert url.endswith("/CIK0000320193.json")
    assert headers["User-Agent"] == FAKE_UA
    cached = tmp_path / "companyfacts" / "CIK0000320193.json"
    assert json.loads(cached.read_text()) == {"facts": {}}
    client.company_facts(320193)  # second call served from cache
    assert len(session.calls) == 1


def test_retries_on_429(tmp_path):
    client, session, clock = make_client(
        tmp_path, [FakeResponse(429, None), FakeResponse(200, {"ok": 1})])
    assert client.company_tickers() == {"ok": 1}
    assert len(session.calls) == 2 and 1.0 in clock.slept


def test_repr_hides_user_agent(tmp_path):
    client, _, _ = make_client(tmp_path, [])
    assert "example.com" not in repr(client)


def test_user_agent_required(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(config.ConfigError):
        config.get_user_agent(env_file=None)
    monkeypatch.setenv("SEC_USER_AGENT", config.PLACEHOLDER_USER_AGENT)
    with pytest.raises(config.ConfigError):
        config.get_user_agent(env_file=None)
    monkeypatch.setenv("SEC_USER_AGENT", FAKE_UA)
    assert config.get_user_agent(env_file=None) == FAKE_UA


def test_ticker_map():
    payload = {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."},
               "1": {"cik_str": 789019, "ticker": "msft", "title": "MICROSOFT CORP"}}
    df = parse_company_tickers(payload)
    assert lookup(df, "msft") == (789019, "MICROSOFT CORP")
    assert format_cik(320193) == "0000320193"
    with pytest.raises(KeyError):
        lookup(df, "ZZZZ")
