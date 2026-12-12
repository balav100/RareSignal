import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from rare.main import app, parse_upload
from rare.model import MODELS, Transform, metrics, optimize


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_score_cost():
    result = metrics(np.array([1, 1, 0, 0]), np.array([0.9, 0.1, 0.8, 0.05]), 0.5)
    assert {key: result[key] for key in ("tp", "fp", "fn", "tn", "cost")} == {
        "tp": 1, "fp": 1, "fn": 1, "tn": 1, "cost": 510,
    }
    assert result["precision"] == result["recall"] == result["f1"] == 0.5


def test_operating_point_prefers_lowest_cost():
    y = np.array([0, 0, 0, 1])
    scores = np.array([0.1, 0.8, 0.4, 0.7])
    thresholds, best, _ = optimize(y, scores)
    assert metrics(y, scores, thresholds[best])["cost"] == 10


def test_fitted_transform_is_independent_of_later_rows():
    training = np.array([[0, 1], [2, 3], [4, 2]])
    transform = Transform.fit(training)
    original = transform.apply(np.array([[3, 5]]))
    extended = transform.apply(np.array([[3, 5], [900, 800]]))
    np.testing.assert_array_equal(original[0], extended[0])
    assert transform.apply(np.array([[np.nan, np.nan]]))[0].tolist() == [0.0, 0.0]


def test_benchmark_protocol(client):
    result = client.get("/api/benchmark").json()
    assert result["population"]["test"] == 16000
    assert result["population"]["positive"] > 0
    assert all(result[model]["average_precision"] >= result["population"]["baseline_ap"] for model in MODELS)
    assert all(len(result[model]["operating_points"]) == 201 for model in MODELS)
    assert result["Random Forest"]["average_precision"] > 0.5
    json.dumps(result, allow_nan=False)


def test_sample_upload(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    sample = client.get("/api/sample.csv")
    response = client.post(
        "/api/score", params={"model": "Random Forest", "percentile": 96},
        content=sample.content, headers={"Content-Type": "text/csv"},
    )
    rows = response.json()["results"]
    assert response.status_code == 200
    assert len(rows) == len(sample.text.splitlines()) - 1
    assert all(0 <= row["score"] <= 1 for row in rows)


def test_parse_validation(client):
    with pytest.raises(ValueError, match="headers"):
        parse_upload(b"class\npos", ["foo"])
    with pytest.raises(ValueError, match="60%"):
        parse_upload(b"foo,class\nna,pos", ["foo"])
    with pytest.raises(ValueError, match="negative"):
        parse_upload(b"foo\n-2", ["foo"])
    query = {"model": "Random Forest", "percentile": 95}
    assert client.post("/api/score", params=query, json={}).status_code == 415
    assert client.post("/api/score", params=query, headers={"Content-Type": "text/csv"}, content=b"x" * 1_500_001).status_code == 413
