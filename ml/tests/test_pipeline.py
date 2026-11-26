"""DEMO fixtures for chronology and validation only."""

import numpy as np
import pandas as pd
import pytest
from ml.ingestion.profile import month, normalize
from ml.preprocessing.features import features, partitions
from ml.training.benchmark import Persistence, backtest, score
from ml.monitoring.report import distribution


def test_month_and_duplicate(tmp_path):
    path = tmp_path / "demo.csv"
    path.write_text(
        "Indice des prix à la production Base 100 2018;\nSecteurs;Févr-2021\nDEMO;102,5\nDEMO;102,5\n",
        encoding="utf8",
    )
    frame, report = normalize(path, "4167")
    assert report["duplicates"] == 1 and frame.value.iloc[0] == 102.5
    assert month("Août-2020").month == 8
    with pytest.raises(ValueError):
        normalize(path, "4166")


@pytest.mark.parametrize("h", [1, 3, 6])
def test_no_future(h):
    s = pd.Series(
        np.arange(1, 101.0), index=pd.date_range("2000", periods=100, freq="MS")
    )
    a, b, c = partitions(s, h)
    assert (
        a.target_month.max() <= b.index.min() and b.target_month.max() <= c.index.min()
    )
    changed = s.copy()
    changed.iloc[61:] *= 8
    pd.testing.assert_frame_equal(
        features(s, h).iloc[:49], features(changed, h).iloc[:49]
    )
    cols = features(s, h).columns
    metrics, _, _ = backtest(Persistence(), pd.concat([a, b]), b, cols)
    assert metrics["mae"] == h


def test_shift_demo():
    assert distribution([1] * 20, [10] * 12)["ks"] == 1
    assert "mape" not in score([0], [1])
