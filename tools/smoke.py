"""Run fixture scoring through the same HTTP endpoint used by the UI."""
import argparse
import json
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def verify(base):
    if urlparse(base).scheme != "https" and urlparse(base).hostname not in {"localhost", "127.0.0.1"}:
        raise ValueError("Public smoke tests require HTTPS.")
    with urlopen(base + "/", timeout=60) as page:
        assert b"<title>RareSignal" in page.read()
    with urlopen(base + "/api/health", timeout=15) as health:
        assert json.load(health) == {"status": "ok"}
    with urlopen(base + "/api/benchmark", timeout=15) as benchmark:
        stats = json.load(benchmark)
    assert stats["population"]["test"] == 16000
    with urlopen(base + "/api/sample.csv", timeout=15) as sample:
        telemetry = sample.read()
    score = Request(
        base + "/api/score?model=Random+Forest&percentile=96",
        data=telemetry, headers={"Content-Type": "text/csv"},
    )
    with urlopen(score, timeout=15) as response:
        output = json.load(response)["results"]
    assert len(output) == len(telemetry.splitlines()) - 1
    print(f"{len(output)} real observations scored. Held-out AP {stats['Random Forest']['average_precision']:.3f}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    verify(parser.parse_args().url.rstrip("/"))
