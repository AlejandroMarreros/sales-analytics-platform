import pandas as pd


def _prepare(dataframe: pd.DataFrame, value_col: str, dim_col: str) -> pd.DataFrame:
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Se espera un pandas.DataFrame")
    for col in (value_col, dim_col):
        if col not in dataframe.columns:
            raise ValueError(f"El DataFrame debe contener la columna {col!r}")
    data = dataframe[[dim_col, value_col]].copy()
    data[value_col] = pd.to_numeric(data[value_col], errors="coerce")
    return data.dropna(subset=[value_col, dim_col])


def pareto(
    dataframe: pd.DataFrame,
    dim_col: str,
    value_col: str = "ventas",
) -> pd.DataFrame:
    """Devuelve contribución y acumulado por dimensión (regla 80/20)."""
    data = _prepare(dataframe, value_col, dim_col)
    grouped = data.groupby(dim_col, as_index=False)[value_col].sum()
    grouped = grouped.sort_values(value_col, ascending=False).reset_index(drop=True)
    total = grouped[value_col].sum()
    if total == 0:
        grouped["porcentaje"] = 0.0
        grouped["acumulado"] = 0.0
        return grouped
    grouped["porcentaje"] = (grouped[value_col] / total * 100).round(2)
    grouped["acumulado"] = grouped["porcentaje"].cumsum().round(2)
    return grouped


def hhi(
    dataframe: pd.DataFrame,
    dim_col: str,
    value_col: str = "ventas",
) -> float:
    """Índice Herfindahl-Hirschman (0-10000). Mide concentración."""
    data = _prepare(dataframe, value_col, dim_col)
    grouped = data.groupby(dim_col)[value_col].sum()
    total = grouped.sum()
    if total == 0:
        return 0.0
    shares = grouped / total
    return float((shares**2).sum() * 10000)
