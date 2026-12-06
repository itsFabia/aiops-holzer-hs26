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
ZIEL_MLTABLE = ZIEL.parent / "nestle_mltable" / "nestle_daily.csv"  # Kopie fuer den Upload nach Azure ML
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


def luecken_fuellen(zeilen: list[dict]) -> list[dict]:
    """Fuellt fehlende Werktage (Boersenfeiertage) auf, damit die Zeitreihe regelmaessig ist (Frequenz B).

    Azure AutoML braucht fuer Zeitreihen eine feste Frequenz. An einem Feiertag gibt es keinen Handel:
    Der Kurs bleibt beim letzten Schlusskurs und die Features beschreiben weiterhin den letzten Handelstag.
    """
    ergebnis = []
    for vorher, nachher in zip(zeilen, zeilen[1:]):
        ergebnis.append(vorher)
        tag = dt.date.fromisoformat(vorher["date"]) + dt.timedelta(days=1)
        ende = dt.date.fromisoformat(nachher["date"])
        while tag < ende:
            if tag.weekday() < 5:
                fuell = dict(nachher)  # Features von 'nachher' beschreiben den letzten Handelstag
                fuell["date"] = tag.isoformat()
                fuell["close"] = vorher["close"]  # kein Handel: Kurs bleibt beim letzten Schlusskurs
                fuell["weekday"] = tag.weekday()
                ergebnis.append(fuell)
            tag += dt.timedelta(days=1)
    ergebnis.append(zeilen[-1])
    return ergebnis


def schreibe_csv(pfad: Path, zeilen: list[dict]) -> None:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with pfad.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(zeilen[0].keys()))
        w.writeheader()
        w.writerows(zeilen)


def main() -> None:
    load_dotenv()
    key = os.getenv("FMP_API_KEY", "").strip()
    if not key:
        sys.exit("FMP_API_KEY fehlt. Lege eine .env mit FMP_API_KEY=... im Projektordner an.")
    # Nur abgeschlossene Handelstage: Der heutige Kurs ist waehrend der Boersenzeit noch kein Schlusskurs
    heute = dt.date.today().isoformat()
    kurse = [k for k in lade_kurse(key) if k["date"] < heute]
    zeilen = luecken_fuellen(baue_zeilen(kurse))
    schreibe_csv(ZIEL, zeilen)
    schreibe_csv(ZIEL_MLTABLE, zeilen)
    print(f"{len(zeilen)} Zeilen geschrieben nach {ZIEL} ({zeilen[0]['date']} bis {zeilen[-1]['date']})")


if __name__ == "__main__":
    main()
