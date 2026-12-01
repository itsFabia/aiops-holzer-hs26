"""Baut den Datensatz fuer Azure AutoML (Zeitreihen-Prognose Nestle, NESN.SW).

Aufruf (im Projektordner, mit aktivierter .venv):
    python scripts/build_nestle_dataset.py

Liest FMP_API_KEY aus .env und schreibt data/nestle_daily.csv.

Wichtig: Alle Features sind um einen Handelstag verschoben (lag 1).
Sonst wuerden Werte vom selben Tag (z. B. Tageshoch) den Schlusskurs verraten.
"""

from __future__ import annotations

import csv
import datetime as dt
import math
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

SYMBOL = "NESN.SW"
VON = "2019-01-01"
ZIEL = Path(__file__).resolve().parent.parent / "data" / "nestle_daily.csv"
URL = "https://financialmodelingprep.com/stable/historical-price-eod/full"


def lade_kurse(key: str) -> list[dict]:
    r = httpx.get(URL, params={"symbol": SYMBOL, "from": VON, "apikey": key}, timeout=30)
    if r.status_code != 200:
        sys.exit(f"FMP antwortet mit Status {r.status_code}. Ist NESN.SW in deinem FMP-Plan enthalten?")
    daten = r.json()
    if isinstance(daten, dict):  # aeltere Antwortform {"historical": [...]}
        daten = daten.get("historical", [])
    if not daten:
        sys.exit("Keine Kursdaten erhalten.")
    return sorted(daten, key=lambda d: d["date"])  # aelteste zuerst


def mittel(werte: list[float]) -> float:
    return sum(werte) / len(werte)


def stdabw(werte: list[float]) -> float:
    m = mittel(werte)
    return math.sqrt(sum((w - m) ** 2 for w in werte) / (len(werte) - 1))


def baue_zeilen(kurse: list[dict]) -> list[dict]:
    close = [float(k["close"]) for k in kurse]
    rendite = [None] + [close[i] / close[i - 1] - 1 for i in range(1, len(close))]
    zeilen = []
    for i in range(21, len(kurse)):
        g = kurse[i - 1]  # gestern: nur diese Werte sind am Morgen bekannt
        fenster5 = close[i - 5:i]
        fenster20 = close[i - 20:i]
        renditen20 = rendite[i - 20:i]
        zeilen.append({
            "date": kurse[i]["date"],
            "close": round(close[i], 4),                       # Zielwert
            "close_lag1": round(close[i - 1], 4),
            "return_lag1": round(rendite[i - 1], 6),
            "high_low_range_lag1": round((float(g["high"]) - float(g["low"])) / close[i - 1], 6),
            "volume_lag1": int(g["volume"]),
            "sma5_lag1": round(mittel(fenster5), 4),
            "sma20_lag1": round(mittel(fenster20), 4),
            "volatility20_lag1": round(stdabw(renditen20), 6),
            "weekday": dt.date.fromisoformat(kurse[i]["date"]).weekday(),
        })
    return zeilen


def main() -> None:
    load_dotenv()
    key = os.getenv("FMP_API_KEY", "").strip()
    if not key:
        sys.exit("FMP_API_KEY fehlt. Lege eine .env mit FMP_API_KEY=... im Projektordner an.")
    # Nur abgeschlossene Handelstage: Der heutige Kurs ist waehrend der Boersenzeit noch kein Schlusskurs
    heute = dt.date.today().isoformat()
    kurse = [k for k in lade_kurse(key) if k["date"] < heute]
    zeilen = baue_zeilen(kurse)
    ZIEL.parent.mkdir(exist_ok=True)
    with ZIEL.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(zeilen[0].keys()))
        w.writeheader()
        w.writerows(zeilen)
    print(f"{len(zeilen)} Zeilen geschrieben nach {ZIEL} ({zeilen[0]['date']} bis {zeilen[-1]['date']})")


if __name__ == "__main__":
    main()
