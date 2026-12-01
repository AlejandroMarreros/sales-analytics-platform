import pandas as pd


def _prepare(dataframe: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("Se espera un pandas.DataFrame")
    if "fecha" not in dataframe.columns:
        raise ValueError("El DataFrame debe contener la columna 'fecha'")
    data = dataframe.copy()
    data["fecha"] = pd.to_datetime(data["fecha"], errors="coerce")
    return data.dropna(subset=["fecha"])


def filter_last_month(dataframe: pd.DataFrame) -> pd.DataFrame:
    data = _prepare(dataframe)
    if data.empty:
        return data
    last = data["fecha"].max()
    start = last.replace(day=1)
    return data[data["fecha"] >= start].copy()


def filter_last_n_months(dataframe: pd.DataFrame, n: int) -> pd.DataFrame:
    if n <= 0:
        raise ValueError("n debe ser un entero positivo")
    data = _prepare(dataframe)
    if data.empty:
        return data
    last = data["fecha"].max().normalize()
    start = last.replace(day=1) - pd.DateOffset(months=n - 1)
    return data[data["fecha"] >= start].copy()


def filter_yoy(dataframe: pd.DataFrame) -> pd.DataFrame:
    data = _prepare(dataframe)
    if data.empty:
        return data
    current_year = data["fecha"].max().year
    return data[data["fecha"].dt.year.isin([current_year, current_year - 1])].copy()


def filter_mom(dataframe: pd.DataFrame) -> pd.DataFrame:
    data = _prepare(dataframe)
    if data.empty:
        return data
    last = data["fecha"].max().replace(day=1)
    prev = last - pd.DateOffset(months=1)
    end = last + pd.DateOffset(months=1)
    return data[(data["fecha"] >= prev) & (data["fecha"] < end)].copy()


def filter_range(dataframe: pd.DataFrame, start, end) -> pd.DataFrame:
    data = _prepare(dataframe)
    start_ts = pd.to_datetime(start)
    end_ts = pd.to_datetime(end)
    if start_ts > end_ts:
        raise ValueError("start no puede ser posterior a end")
    return data[(data["fecha"] >= start_ts) & (data["fecha"] <= end_ts)].copy()
