"""Daten von Financial Modeling Prep (FMP) holen.

Der API-Key kommt nur aus der Umgebungsvariable FMP_API_KEY
(lokal aus der Datei .env, auf render.com als Environment Variable).
Ohne Key laeuft die App im Demo-Modus mit festen Beispielwerten.
So funktionieren Tests und CI auch ohne Key und ohne Internet.
"""

from __future__ import annotations

import os
from typing import Optional

import httpx

from app.quality import Kennzahlen

FMP_BASE = "https://financialmodelingprep.com/stable"
TIMEOUT = 10.0

# Beispielwerte fuer den Demo-Modus (gerundet, nur zum Testen, keine aktuellen Daten)
DEMO_DATEN = {
    "NESN.SW": Kennzahlen("NESN.SW", kgv=18.5, verschuldungsgrad=1.6, operative_marge=0.16, dividendenrendite=0.038),
    "NOVN.SW": Kennzahlen("NOVN.SW", kgv=17.0, verschuldungsgrad=0.7, operative_marge=0.30, dividendenrendite=0.035),
    "ROG.SW":  Kennzahlen("ROG.SW",  kgv=16.0, verschuldungsgrad=1.2, operative_marge=0.29, dividendenrendite=0.037),
    "UBSG.SW": Kennzahlen("UBSG.SW", kgv=14.0, verschuldungsgrad=3.5, operative_marge=0.12, dividendenrendite=0.025),
    "ABBN.SW": Kennzahlen("ABBN.SW", kgv=27.0, verschuldungsgrad=0.5, operative_marge=0.18, dividendenrendite=0.018),
}


def api_key() -> Optional[str]:
    key = os.getenv("FMP_API_KEY", "").strip()
    return key or None


def demo_modus() -> bool:
    return api_key() is None


def _erste_zahl(daten: dict, *namen: str) -> Optional[float]:
    """FMP hat die Feldnamen zwischen API-Versionen geaendert. Wir nehmen das erste vorhandene Feld."""
    for n in namen:
        wert = daten.get(n)
        if isinstance(wert, (int, float)):
            return float(wert)
    return None


def kennzahlen_von_fmp(ticker: str, client: httpx.Client) -> Kennzahlen:
    r = client.get(f"{FMP_BASE}/ratios-ttm", params={"symbol": ticker, "apikey": api_key()})
    r.raise_for_status()
    daten = r.json()
    if isinstance(daten, list):
        daten = daten[0] if daten else {}
    return Kennzahlen(
        ticker=ticker,
        kgv=_erste_zahl(daten, "priceToEarningsRatioTTM", "peRatioTTM"),
        verschuldungsgrad=_erste_zahl(daten, "debtToEquityRatioTTM", "debtEquityRatioTTM"),
        operative_marge=_erste_zahl(daten, "operatingProfitMarginTTM"),
        dividendenrendite=_erste_zahl(daten, "dividendYieldTTM", "dividendYielTTM"),
    )


def lade_kennzahlen(tickers: list[str]) -> tuple[list[Kennzahlen], list[str], str]:
    """Gibt (Kennzahlen, Fehler, Quelle) zurueck. Fehler bei einzelnen Tickern brechen nicht alles ab."""
    if demo_modus():
        gefunden = [DEMO_DATEN[t] for t in tickers if t in DEMO_DATEN]
        fehler = [f"{t}: keine Demo-Daten" for t in tickers if t not in DEMO_DATEN]
        return gefunden, fehler, "demo"

    gefunden, fehler = [], []
    with httpx.Client(timeout=TIMEOUT) as client:
        for t in tickers:
            try:
                gefunden.append(kennzahlen_von_fmp(t, client))
            except httpx.HTTPStatusError as e:
                # Den Key nie ins Log oder in die Antwort schreiben, darum nur den Statuscode
                fehler.append(f"{t}: FMP antwortet mit Status {e.response.status_code}")
            except httpx.HTTPError:
                fehler.append(f"{t}: FMP nicht erreichbar")
    return gefunden, fehler, "fmp"
