import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(autouse=True)
def ohne_key(monkeypatch):
    # Tests laufen immer im Demo-Modus, auch wenn lokal eine .env existiert
    monkeypatch.delenv("FMP_API_KEY", raising=False)


client = TestClient(app)


def test_root_leitet_auf_docs_weiter():
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307)
    assert r.headers["location"] == "/docs"


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["modus"] == "demo"


def test_quality_check_demo():
    r = client.post("/quality-check", json={"tickers": ["NESN.SW", "NOVN.SW", "ROG.SW"], "top_n": 2})
    assert r.status_code == 200
    daten = r.json()
    assert daten["quelle"] == "demo"
    assert len(daten["rangliste"]) == 2
    assert daten["rangliste"][0]["score"] >= daten["rangliste"][1]["score"]


def test_unbekannter_ticker_wird_als_fehler_gemeldet():
    r = client.post("/quality-check", json={"tickers": ["NESN.SW", "GIBTSNICHT"], "top_n": 3})
    assert r.status_code == 200
    assert any("GIBTSNICHT" in f for f in r.json()["fehler"])


def test_ungueltige_eingabe():
    assert client.post("/quality-check", json={"tickers": [], "top_n": 3}).status_code == 422
    assert client.post("/quality-check", json={"tickers": ["DROP TABLE;"], "top_n": 3}).status_code == 422
    assert client.post("/quality-check", json={"tickers": ["NESN.SW"], "top_n": 0}).status_code == 422
