"""SHA-256-Pruefliste fuer die wichtigen Artefakte (Supply Chain, OWASP LLM04).

Erzeugen (lokal, nach jeder gewollten Aenderung):   python scripts/checksums.py
Pruefen (in der CI-Pipeline):                       python scripts/checksums.py --check

Zeilenenden werden vor dem Hashen auf LF vereinheitlicht. So ergibt dieselbe Datei
unter Windows (CRLF) und in der Pipeline unter Linux (LF) denselben Hash.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LISTE = ROOT / "SHA256SUMS"

# Welche Dateien geschuetzt werden: Code, Abhaengigkeiten, Trainingsdaten
MUSTER = [
    "app/*.py",
    "requirements.txt",
    "requirements-dev.txt",
    "scripts/build_nestle_dataset.py",
    "data/nestle_mltable/MLTable",
    "data/nestle_mltable/nestle_daily.csv",
    "guardrail/regeln.json",
]


def sha256(pfad: Path) -> str:
    inhalt = pfad.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(inhalt).hexdigest()


def dateien() -> list[Path]:
    gefunden = []
    for m in MUSTER:
        gefunden.extend(sorted(ROOT.glob(m)))
    return gefunden


def erzeugen() -> None:
    zeilen = [f"{sha256(p)}  {p.relative_to(ROOT).as_posix()}" for p in dateien()]
    LISTE.write_text("\n".join(zeilen) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(zeilen)} Hashes geschrieben nach {LISTE.name}")


def pruefen() -> int:
    erwartet = {}
    for zeile in LISTE.read_text(encoding="utf-8").splitlines():
        if zeile.strip():
            h, name = zeile.split("  ", 1)
            erwartet[name] = h
    fehler = 0
    aktuell = {p.relative_to(ROOT).as_posix(): p for p in dateien()}
    for name, h in erwartet.items():
        p = ROOT / name
        if not p.exists():
            print(f"FEHLT     {name}")
            fehler += 1
        elif sha256(p) != h:
            print(f"GEAENDERT {name}")
            fehler += 1
        else:
            print(f"OK        {name}")
    for name in aktuell.keys() - erwartet.keys():
        print(f"NEU       {name} (nicht in der Pruefliste)")
        fehler += 1
    print("Alle Hashes stimmen." if fehler == 0 else f"{fehler} Problem(e) gefunden.")
    return 1 if fehler else 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(pruefen())
    erzeugen()
