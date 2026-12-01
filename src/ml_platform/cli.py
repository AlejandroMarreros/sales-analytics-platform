from pathlib import Path

import pandas as pd
import typer

from ml_platform.analysis.advanced import hhi, pareto
from ml_platform.analysis.aggregations import aggregate_by_date
from ml_platform.analysis.periods import (
    filter_last_month,
    filter_last_n_months,
    filter_mom,
    filter_range,
    filter_yoy,
)
from ml_platform.ingestion.reader_factory import ReaderFactory
from ml_platform.preprocessing.cleaning.cleaner import Cleaner
from ml_platform.preprocessing.column_detection.detector import ColumnDetector
from ml_platform.preprocessing.normalization.normalizer import Normalizer
from ml_platform.preprocessing.quality.analyzer import QualityAnalyzer

FORBIDDEN_OUTPUT_PATHS = (
    "/etc",
    "/usr",
    "/boot",
    "/sys",
    "/proc",
    "/dev",
    "/var/lib",
)

app = typer.Typer(
    help="Plataforma modular para ingestión, validación, limpieza y análisis de ventas.",
    no_args_is_help=True,
)


def _check_output_path(output: Path) -> None:
    resolved = output.resolve()
    for forbidden in FORBIDDEN_OUTPUT_PATHS:
        if str(resolved).startswith(forbidden):
            raise ValueError(
                f"No se puede exportar a {forbidden} (path resuelto: {resolved})"
            )


def _load_and_prepare(path: Path) -> pd.DataFrame:
    reader = ReaderFactory.create(path)
    dataframe = reader.read(path)
    detection = ColumnDetector().detect(dataframe)
    normalized = Normalizer().normalize(dataframe, detection)
    cleaned = Cleaner().clean(normalized.dataframe)
    return cleaned.dataframe


def _apply_period(dataframe: pd.DataFrame, period: str, n: int, start, end) -> pd.DataFrame:
    if period == "all":
        return dataframe
    if period == "last_month":
        return filter_last_month(dataframe)
    if period == "last_n_months":
        return filter_last_n_months(dataframe, n)
    if period == "yoy":
        return filter_yoy(dataframe)
    if period == "mom":
        return filter_mom(dataframe)
    if period == "range":
        if start is None or end is None:
            raise typer.BadParameter("--start y --end son obligatorios con --period range")
        return filter_range(dataframe, start, end)
    raise typer.BadParameter(f"Periodo no soportado: {period}")


@app.command()
def ingest(path: Path) -> None:
    """Lee un archivo y muestra las columnas detectadas."""
    reader = ReaderFactory.create(path)
    dataframe = reader.read(path)
    detection = ColumnDetector().detect(dataframe)

    typer.echo(f"Archivo: {path}")
    typer.echo(f"Filas: {len(dataframe)}")
    typer.echo(f"Columnas: {list(dataframe.columns)}")
    typer.echo("Detección:")
    for match in detection.matches:
        typer.echo(
            f"  {match.column!r} -> {match.concept or 'desconocido'} "
            f"({match.match_type}, confianza {match.confidence})"
        )


@app.command()
def analyze(
    path: Path,
    period: str = typer.Option(
        "all",
        "--period",
        "-p",
        help="all | last_month | last_n_months | yoy | mom | range",
    ),
    n: int = typer.Option(3, "--n", help="Meses hacia atrás para last_n_months"),
    start: str | None = typer.Option(None, "--start", help="Inicio (YYYY-MM-DD) para range"),
    end: str | None = typer.Option(None, "--end", help="Fin (YYYY-MM-DD) para range"),
    freq: str = typer.Option("ME", "--freq", help="Frecuencia de agregación (D, ME, YE)"),
) -> None:
    """Calcula métricas con filtro de periodo opcional y agregación por fecha."""
    dataframe = _load_and_prepare(path)
    dataframe = _apply_period(dataframe, period, n, start, end)

    if "ventas" not in dataframe.columns:
        typer.echo("No se detectó la columna 'ventas'. No se puede analizar.")
        raise typer.Exit(code=1)

    total_ventas = float(dataframe["ventas"].sum())
    total_costos = (
        float(dataframe["costos"].sum()) if "costos" in dataframe.columns else 0.0
    )
    utilidad = total_ventas - total_costos
    margen = (utilidad / total_ventas * 100) if total_ventas else 0.0

    typer.echo(f"Archivo: {path}")
    typer.echo(f"Periodo: {period}")
    typer.echo(f"Filas analizadas: {len(dataframe)}")
    typer.echo(f"Ventas totales: {total_ventas:,.2f}")
    typer.echo(f"Costos totales: {total_costos:,.2f}")
    typer.echo(f"Utilidad: {utilidad:,.2f}")
    typer.echo(f"Margen: {margen:.2f}%")

    if "fecha" in dataframe.columns and freq:
        agg = aggregate_by_date(dataframe, freq=freq)
        typer.echo("")
        typer.echo("Agregación por fecha:")
        typer.echo(agg.to_string(index=False))


@app.command()
def quality(path: Path) -> None:
    """Analiza la calidad del archivo: nulos, cardinalidad, outliers."""
    reader = ReaderFactory.create(path)
    dataframe = reader.read(path)
    report = QualityAnalyzer().analyze(dataframe)

    typer.echo(f"Archivo: {path}")
    typer.echo(report.to_markdown())


@app.command()
def export(
    path: Path,
    output: Path = typer.Option(..., "--output", "-o", help="Archivo de salida"),
    fmt: str = typer.Option("parquet", "--format", "-f", help="parquet | csv"),
) -> None:
    """Exporta el DataFrame limpio a Parquet o CSV."""
    dataframe = _load_and_prepare(path)

    _check_output_path(output)

    if fmt == "parquet":
        dataframe.to_parquet(output, index=False)
    elif fmt == "csv":
        dataframe.to_csv(output, index=False, encoding="utf-8")
    else:
        typer.echo(f"Formato no soportado: {fmt}")
        raise typer.Exit(code=1)

    typer.echo(f"Exportado: {output} ({len(dataframe)} filas, formato {fmt})")


@app.command()
def advanced(
    path: Path,
    dim: str = typer.Option(..., "--dim", "-d", help="Columna de dimensión (cliente, producto...)"),
    value: str = typer.Option("ventas", "--value", "-v", help="Columna de valor"),
) -> None:
    """Análisis de concentración: Pareto (80/20) e índice HHI."""
    dataframe = _load_and_prepare(path)

    if dim not in dataframe.columns:
        typer.echo(f"No existe la columna {dim!r}.")
        raise typer.Exit(code=1)
    if value not in dataframe.columns:
        typer.echo(f"No existe la columna {value!r}.")
        raise typer.Exit(code=1)

    table = pareto(dataframe, dim_col=dim, value_col=value)
    index = hhi(dataframe, dim_col=dim, value_col=value)

    typer.echo(f"Archivo: {path}")
    typer.echo(f"Dimensión: {dim} | Valor: {value}")
    typer.echo(f"HHI: {index:.2f} ({_hhi_label(index)})")
    typer.echo("")
    typer.echo(table.to_string(index=False))


def _hhi_label(index: float) -> str:
    if index < 1500:
        return "competitivo"
    if index < 2500:
        return "moderadamente concentrado"
    return "altamente concentrado"


if __name__ == "__main__":
    app()
