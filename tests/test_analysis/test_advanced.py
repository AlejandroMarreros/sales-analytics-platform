import pandas as pd
import pytest

from ml_platform.analysis.advanced import hhi, pareto


def _df():
    return pd.DataFrame(
        {
            "cliente": ["A", "A", "B", "C", "C", "C"],
            "ventas": [100, 100, 50, 25, 25, 50],
        }
    )


def test_pareto_orders_and_accumulates():
    result = pareto(_df(), dim_col="cliente")
    assert list(result["cliente"]) == ["A", "C", "B"]
    assert result["porcentaje"].iloc[0] == pytest.approx(57.14)
    assert result["acumulado"].iloc[-1] == pytest.approx(100.0)


def test_pareto_raises_missing_column():
    with pytest.raises(ValueError):
        pareto(pd.DataFrame({"ventas": [1]}), dim_col="cliente")


def test_hhi_concentrated():
    df = pd.DataFrame({"cliente": ["A", "A"], "ventas": [100, 100]})
    assert hhi(df, dim_col="cliente") == pytest.approx(10000.0)


def test_hhi_diversified():
    df = pd.DataFrame({"cliente": ["A", "B", "C", "D"], "ventas": [25, 25, 25, 25]})
    assert hhi(df, dim_col="cliente") == pytest.approx(2500.0)


def test_hhi_empty_total_returns_zero():
    df = pd.DataFrame({"cliente": ["A", "B"], "ventas": [0, 0]})
    assert hhi(df, dim_col="cliente") == 0.0


def test_hhi_raises_missing_column():
    with pytest.raises(ValueError):
        hhi(pd.DataFrame({"ventas": [1]}), dim_col="cliente")
