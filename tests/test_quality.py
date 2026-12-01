from app.quality import Kennzahlen, punkte_dividende, punkte_kgv, quality_score, rangliste


def test_kgv_negativ_gibt_null():
    assert punkte_kgv(-5) == 0
    assert punkte_kgv(None) == 0


def test_kgv_tief_gibt_volle_punkte():
    assert punkte_kgv(10) == 25


def test_sehr_hohe_dividende_ist_warnsignal():
    assert punkte_dividende(0.12) < punkte_dividende(0.04)


def test_score_zwischen_0_und_100():
    gut = Kennzahlen("A", kgv=10, verschuldungsgrad=0.1, operative_marge=0.4, dividendenrendite=0.05)
    schlecht = Kennzahlen("B", kgv=-3, verschuldungsgrad=5, operative_marge=-0.1, dividendenrendite=0)
    assert quality_score(gut)["score"] == 100
    assert quality_score(schlecht)["score"] == 0


def test_fehlende_kennzahlen_werden_gemeldet():
    k = Kennzahlen("C", kgv=None, verschuldungsgrad=1, operative_marge=0.1, dividendenrendite=None)
    assert quality_score(k)["fehlende_kennzahlen"] == ["kgv", "dividendenrendite"]


def test_rangliste_sortiert_und_kuerzt():
    liste = [
        Kennzahlen("X", 30, 2, 0.05, 0.01),
        Kennzahlen("Y", 12, 0.3, 0.25, 0.04),
        Kennzahlen("Z", 20, 1, 0.15, 0.03),
    ]
    r = rangliste(liste, top_n=2)
    assert [e["ticker"] for e in r] == ["Y", "Z"]
    assert r[0]["rang"] == 1
