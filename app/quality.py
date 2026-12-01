"""Business-Logik: Quality-Score fuer Aktien.

Die Funktionen hier kennen keine API und kein Netzwerk. So lassen sie sich
einfach testen und spaeter in jeder Umgebung gleich verwenden.

Der Score geht von 0 bis 100. Jede Kennzahl bringt 0 bis 25 Punkte:
- KGV (P/E): tief ist besser, aber negativ (Verlust) gibt 0 Punkte
- Verschuldungsgrad (Debt/Equity): tief ist besser
- Operative Marge: hoch ist besser
- Dividendenrendite: hoch ist besser, aber sehr hohe Werte gelten als Warnsignal
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Kennzahlen:
    ticker: str
    kgv: Optional[float]               # Kurs-Gewinn-Verhaeltnis
    verschuldungsgrad: Optional[float] # Debt / Equity
    operative_marge: Optional[float]   # als Anteil, z. B. 0.17 = 17 %
    dividendenrendite: Optional[float] # als Anteil, z. B. 0.03 = 3 %


def _linear(wert: float, gut: float, schlecht: float, max_punkte: float = 25.0) -> float:
    """Gibt volle Punkte bei 'gut', 0 Punkte bei 'schlecht' und linear dazwischen."""
    if gut == schlecht:
        return 0.0
    anteil = (wert - schlecht) / (gut - schlecht)
    return round(max(0.0, min(1.0, anteil)) * max_punkte, 2)


def punkte_kgv(kgv: Optional[float]) -> float:
    if kgv is None or kgv <= 0:
        return 0.0
    # KGV 12 oder tiefer = volle Punkte, ab 40 = 0 Punkte
    return _linear(kgv, gut=12, schlecht=40)


def punkte_verschuldung(de: Optional[float]) -> float:
    if de is None or de < 0:
        return 0.0
    # D/E 0.3 oder tiefer = volle Punkte, ab 2.5 = 0 Punkte
    return _linear(de, gut=0.3, schlecht=2.5)


def punkte_marge(marge: Optional[float]) -> float:
    if marge is None:
        return 0.0
    # 25 % oder mehr = volle Punkte, 0 % oder weniger = 0 Punkte
    return _linear(marge, gut=0.25, schlecht=0.0)


def punkte_dividende(rendite: Optional[float]) -> float:
    if rendite is None or rendite <= 0:
        return 0.0
    if rendite > 0.08:
        # Sehr hohe Rendite ist oft ein Zeichen fuer einen gefallenen Kurs
        return 10.0
    # 4 % oder mehr = volle Punkte
    return _linear(rendite, gut=0.04, schlecht=0.0)


def quality_score(k: Kennzahlen) -> dict:
    teil = {
        "kgv": punkte_kgv(k.kgv),
        "verschuldungsgrad": punkte_verschuldung(k.verschuldungsgrad),
        "operative_marge": punkte_marge(k.operative_marge),
        "dividendenrendite": punkte_dividende(k.dividendenrendite),
    }
    fehlend = [name for name, wert in {
        "kgv": k.kgv,
        "verschuldungsgrad": k.verschuldungsgrad,
        "operative_marge": k.operative_marge,
        "dividendenrendite": k.dividendenrendite,
    }.items() if wert is None]
    return {
        "score": round(sum(teil.values()), 1),
        "teilpunkte": teil,
        "fehlende_kennzahlen": fehlend,
    }


def rangliste(liste: list[Kennzahlen], top_n: int) -> list[dict]:
    """Berechnet den Score fuer alle Titel und gibt die besten top_n zurueck."""
    resultate = []
    for k in liste:
        s = quality_score(k)
        resultate.append({
            "ticker": k.ticker,
            "score": s["score"],
            "kennzahlen": {
                "kgv": k.kgv,
                "verschuldungsgrad": k.verschuldungsgrad,
                "operative_marge": k.operative_marge,
                "dividendenrendite": k.dividendenrendite,
            },
            "teilpunkte": s["teilpunkte"],
            "fehlende_kennzahlen": s["fehlende_kennzahlen"],
        })
    resultate.sort(key=lambda r: r["score"], reverse=True)
    for i, r in enumerate(resultate, start=1):
        r["rang"] = i
    return resultate[:top_n]
