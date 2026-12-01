# aiops-holzer-hs26
AIOps Finanz-Assistent: FastAPI, render.com, Azure ML, Guardrail (FHNW HS26)

## Aktien-Quality-Check (DevOps)
Input: Liste von Tickern und Anzahl Top-Titel. Output: Rangliste mit Quality-Score (0 bis 100) aus
KGV, Verschuldungsgrad, operativer Marge und Dividendenrendite. Die Daten kommen von Financial Modeling Prep (FMP).
Ohne `FMP_API_KEY` laeuft die App im Demo-Modus mit festen Beispielwerten.

### Lokal starten (Windows PowerShell)
```
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env      # danach den echten Key in .env eintragen
uvicorn app.main:app --reload
```
Dann http://127.0.0.1:8000/docs oeffnen.

Beispiel-Request fuer `POST /quality-check`:
```json
{"tickers": ["NESN.SW", "NOVN.SW", "ROG.SW"], "top_n": 2}
```

### Tests
```
pytest
```

### render.com
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Environment Variable: `FMP_API_KEY`

## Datensatz fuer Azure ML
```
python scripts/build_nestle_dataset.py
```
Schreibt `data/nestle_daily.csv` (Zielwert `close`, Zeitspalte `date`, alle Features um einen Handelstag verschoben).

## Sicherheit
Der FMP-Key steht nur in `.env` (lokal, durch `.gitignore` ausgeschlossen) oder als Environment Variable auf render.com.
