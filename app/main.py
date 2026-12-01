"""FastAPI-App: Aktien-Quality-Check.

Lokal starten:  uvicorn app.main:app --reload
Dann im Browser: http://127.0.0.1:8000/docs
"""

from __future__ import annotations

import logging
import time

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field, field_validator

load_dotenv()  # liest FMP_API_KEY aus .env, falls vorhanden

from app import fmp  # noqa: E402  (erst nach load_dotenv importieren)
from app.quality import rangliste  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("quality-check")

VERSION = "0.1.0"

app = FastAPI(
    title="Aktien-Quality-Check",
    description="Bewertet Aktien anhand von KGV, Verschuldungsgrad, operativer Marge und Dividendenrendite.",
    version=VERSION,
)


class QualityRequest(BaseModel):
    tickers: list[str] = Field(..., min_length=1, max_length=20, examples=[["NESN.SW", "NOVN.SW", "ROG.SW"]])
    top_n: int = Field(3, ge=1, le=20)

    @field_validator("tickers")
    @classmethod
    def tickers_bereinigen(cls, werte: list[str]) -> list[str]:
        sauber = []
        for w in werte:
            w = w.strip().upper()
            if not w or len(w) > 15 or not all(c.isalnum() or c in ".-^" for c in w):
                raise ValueError(f"Ungueltiger Ticker: {w!r}")
            if w not in sauber:
                sauber.append(w)
        return sauber


class Kennzahlenwerte(BaseModel):
    kgv: float | None
    verschuldungsgrad: float | None
    operative_marge: float | None
    dividendenrendite: float | None


class Eintrag(BaseModel):
    rang: int
    ticker: str
    score: float
    kennzahlen: Kennzahlenwerte
    teilpunkte: dict[str, float]
    fehlende_kennzahlen: list[str]


class QualityResponse(BaseModel):
    quelle: str
    anzahl_angefragt: int
    rangliste: list[Eintrag]
    fehler: list[str]


@app.get("/", include_in_schema=False)
def root():
    # Startseite leitet auf die interaktive API-Doku weiter, statt 404 zu geben
    return RedirectResponse(url="/docs")


@app.get("/health")
def health():
    return {"status": "ok", "version": VERSION, "modus": "demo" if fmp.demo_modus() else "fmp"}


@app.post("/quality-check", response_model=QualityResponse)
def quality_check(req: QualityRequest):
    start = time.perf_counter()
    kennzahlen, fehler, quelle = fmp.lade_kennzahlen(req.tickers)
    if not kennzahlen:
        raise HTTPException(status_code=502, detail={"meldung": "Keine Daten erhalten", "fehler": fehler})
    resultat = rangliste(kennzahlen, req.top_n)
    dauer_ms = round((time.perf_counter() - start) * 1000)
    log.info("quality-check tickers=%s top_n=%s quelle=%s dauer_ms=%s fehler=%s",
             req.tickers, req.top_n, quelle, dauer_ms, len(fehler))
    return QualityResponse(quelle=quelle, anzahl_angefragt=len(req.tickers), rangliste=resultat, fehler=fehler)
