import pandas as pd
import pytest

from ml_platform.analysis.periods import (
    filter_last_month,
    filter_last_n_months,
    filter_mom,
    filter_range,
    filter_yoy,
)


def _df():
    return pd.DataFrame(
        {
            "fecha": pd.to_datetime(
                [
                    "2025-11-15",
                    "2025-12-15",
                    "2026-01-10",
                    "2026-01-20",
                    "2026-02-05",
                ]
            ),
            "ventas": [10, 20, 30, 40, 50],
        }
    )


def test_filter_last_month():
    result = filter_last_month(_df())
    assert len(result) == 1
    assert result["fecha"].dt.month.iloc[0] == 2


def test_filter_last_n_months():
    result = filter_last_n_months(_df(), 3)
    assert set(result["fecha"].dt.month) == {12, 1, 2}
    assert len(result) == 4


def test_filter_yoy():
    result = filter_yoy(_df())
    assert set(result["fecha"].dt.year) == {2025, 2026}


def test_filter_mom():
    result = filter_mom(_df())
    assert set(result["fecha"].dt.month) == {1, 2}


def test_filter_range():
    result = filter_range(_df(), "2026-01-01", "2026-01-31")
    assert len(result) == 2


def test_periods_raise_without_fecha():
    with pytest.raises(ValueError):
        filter_last_month(pd.DataFrame({"ventas": [1]}))
