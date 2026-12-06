# aiops-holzer-hs26

Projektarbeit im Modul AI Operations (FHNW, HS 2026), Fabia Holzer.

Ein kleiner Finanz-Assistent auf Basis von Daten von Financial Modeling Prep (FMP):

- **DevOps:** API für einen Aktien-Quality-Check (FastAPI, lokal und auf render.com)
- **Azure ML:** Datensatz und Test-Notebook für eine Kursprognose von Nestlé (NESN.SW) mit AutoML
- **Security:** CI-Pipeline mit Supply-Chain-Prüfungen und Regex-Regeln für die Guardrail

## Aufbau

| Ordner / Datei | Inhalt |
|---|---|
| `app/` | API (`main.py`), Score-Logik (`quality.py`), FMP-Anbindung (`fmp.py`) |
| `tests/` | Tests für API, Score, Datensatz und Guardrail-Regeln |
| `scripts/` | Datensatz für Azure ML bauen, SHA-256-Prüfliste erzeugen und prüfen |
| `data/nestle_mltable/` | Trainingsdaten und MLTable für den Upload nach Azure ML |
| `notebooks/` | Aufruf des Azure-Endpoints |
| `guardrail/regeln.json` | Regex-Regeln für den Anonymizer |
| `.github/` | CI-Pipeline und Dependabot |
| `SHA256SUMS` | Prüfliste für Code, Abhängigkeiten, Daten und Guardrail-Regeln |

## Lokal starten (Windows)

```
python -m venv .venv
.\.venv\Scripts\activate
pip install --require-hashes -r requirements-dev.txt
copy .env.example .env      # FMP-Key eintragen
uvicorn app.main:app --reload
```

API-Doku: http://127.0.0.1:8000/docs. Ohne Key läuft die App mit Beispielwerten (Demo-Modus).

Beispiel für `POST /quality-check`:

```json
{"tickers": ["NESN.SW", "NOVN.SW", "ROG.SW"], "top_n": 2}
```

## Tests und Prüfungen

```
pytest
python scripts/checksums.py --check
```

Nach einer gewollten Änderung an Code, Daten oder Regeln die Prüfliste neu erzeugen: `python scripts/checksums.py`.

Die Abhängigkeiten stehen in `requirements.in`. Daraus entsteht `requirements.txt` mit Hashes:

```
uv pip compile requirements.in --universal --python-version 3.12 --generate-hashes -o requirements.txt
```

## Deployment auf render.com

- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment Variable: `FMP_API_KEY`

Live: https://aiops-holzer-hs26.onrender.com

## Datensatz für Azure ML

```
python scripts/build_nestle_dataset.py
```

Alle Features stammen vom Vortag, damit sie den Schlusskurs nicht verraten. Börsenfeiertage werden aufgefüllt, damit die Zeitreihe regelmässig ist (Werktage).

Der FMP-Key liegt nur in `.env` (nicht im Repo) bzw. als Environment Variable auf render.com.
