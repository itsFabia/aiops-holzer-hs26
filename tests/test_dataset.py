import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("ds", Path(__file__).parent.parent / "scripts" / "build_nestle_dataset.py")
ds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ds)


def _kurse(n=40):
    return [{"date": f"2024-01-{i+1:02d}" if i < 31 else f"2024-02-{i-30:02d}",
             "close": 100 + i, "high": 101 + i, "low": 99 + i, "volume": 1000 + i} for i in range(n)]


def test_features_nur_aus_vortag():
    zeilen = ds.baue_zeilen(_kurse())
    z = zeilen[0]
    # close_lag1 muss der Schlusskurs vom Vortag sein und nie der Zielwert selbst
    assert z["close_lag1"] == z["close"] - 1
    assert all(r["close_lag1"] < r["close"] for r in zeilen)


def test_spalten():
    z = ds.baue_zeilen(_kurse())[0]
    assert list(z)[:2] == ["date", "close"]
