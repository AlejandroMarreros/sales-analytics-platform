from pathlib import Path

from typer.testing import CliRunner

from ml_platform.cli import app

runner = CliRunner()


def test_cli_ingest_shows_columns(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "fecha,producto,ventas,costos\n2026-01-01,A,1000,600\n2026-01-02,B,1500,900\n",
        encoding="utf-8",
    )

    result = runner.invoke(app, ["ingest", str(csv)])

    assert result.exit_code == 0
    assert "ventas" in result.stdout
    assert "costos" in result.stdout


def test_cli_analyze_computes_metrics(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "ventas,costos\n1000,600\n1500,900\n",
        encoding="utf-8",
    )

    result = runner.invoke(app, ["analyze", str(csv)])

    assert result.exit_code == 0
    assert "2,500.00" in result.stdout
    assert "1,500.00" in result.stdout
    assert "1,000.00" in result.stdout
    assert "40.00" in result.stdout


def test_cli_export_csv(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "ventas,costos\n1000,600\n1500,900\n",
        encoding="utf-8",
    )
    output = tmp_path / "out.csv"

    result = runner.invoke(
        app,
        ["export", str(csv), "--output", str(output), "--format", "csv"],
    )

    assert result.exit_code == 0
    assert output.exists()


def test_cli_export_parquet(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "ventas,costos\n1000,600\n1500,900\n",
        encoding="utf-8",
    )
    output = tmp_path / "out.parquet"

    result = runner.invoke(
        app,
        ["export", str(csv), "--output", str(output), "--format", "parquet"],
    )

    assert result.exit_code == 0
    assert output.exists()


def test_cli_export_unsupported_format_fails(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "ventas,costos\n1000,600\n",
        encoding="utf-8",
    )
    output = tmp_path / "out.xyz"

    result = runner.invoke(
        app,
        ["export", str(csv), "--output", str(output), "--format", "xml"],
    )

    assert result.exit_code == 1


def test_cli_analyze_fails_without_sales_column(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "producto,precio\nA,100\n",
        encoding="utf-8",
    )

    result = runner.invoke(app, ["analyze", str(csv)])

    assert result.exit_code == 1


def test_cli_quality_reports_stats(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "ventas,costos\n1000,600\n1500,\n",
        encoding="utf-8",
    )

    result = runner.invoke(app, ["quality", str(csv)])

    assert result.exit_code == 0
    assert "ventas" in result.stdout
    assert "costos" in result.stdout


def test_cli_export_rejects_forbidden_path(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "ventas,costos\n1000,600\n",
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        ["export", str(csv), "--output", "/etc/passwd", "--format", "csv"],
    )

    assert result.exit_code != 0
    assert result.exception is not None
    assert "no se puede exportar" in str(result.exception).lower()


def test_cli_export_accepts_normal_path(tmp_path: Path) -> None:
    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "ventas,costos\n1000,600\n",
        encoding="utf-8",
    )
    output = tmp_path / "out.csv"

    result = runner.invoke(
        app,
        ["export", str(csv), "--output", str(output), "--format", "csv"],
    )

    assert result.exit_code == 0
    assert output.exists()


def test_analyze_with_period_yoy(tmp_path):
    from typer.testing import CliRunner
    from ml_platform.cli import app

    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "fecha,ventas,costos\n"
        "2025-01-10,100,50\n"
        "2026-01-10,200,80\n",
        encoding="utf-8",
    )
    runner = CliRunner()
    result = runner.invoke(app, ["analyze", str(csv), "--period", "yoy"])
    assert result.exit_code == 0
    assert "Ventas totales: 300.00" in result.stdout


def test_analyze_with_period_range(tmp_path):
    from typer.testing import CliRunner
    from ml_platform.cli import app

    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "fecha,ventas,costos\n"
        "2026-01-10,100,50\n"
        "2026-02-10,200,80\n",
        encoding="utf-8",
    )
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["analyze", str(csv), "--period", "range", "--start", "2026-01-01", "--end", "2026-01-31"],
    )
    assert result.exit_code == 0
    assert "Ventas totales: 100.00" in result.stdout


def test_advanced_cli_reports_hhi_and_pareto(tmp_path):
    from typer.testing import CliRunner
    from ml_platform.cli import app

    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "fecha,cliente,ventas,costos\n"
        "2026-01-10,A,100,50\n"
        "2026-01-11,A,100,50\n"
        "2026-01-12,B,50,20\n",
        encoding="utf-8",
    )
    runner = CliRunner()
    result = runner.invoke(app, ["advanced", str(csv), "--dim", "cliente"])
    assert result.exit_code == 0
    assert "HHI:" in result.stdout
    assert "A" in result.stdout


def test_advanced_cli_fails_on_missing_dim(tmp_path):
    from typer.testing import CliRunner
    from ml_platform.cli import app

    csv = tmp_path / "ventas.csv"
    csv.write_text(
        "fecha,ventas\n2026-01-10,100\n",
        encoding="utf-8",
    )
    runner = CliRunner()
    result = runner.invoke(app, ["advanced", str(csv), "--dim", "cliente"])
    assert result.exit_code == 1
