from pathlib import Path

import duckdb
import pandas as pd
import pytest

from pyfetch2csv.export import ExportError, export_dataframe


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame({"id": [1, 2, 3], "name": ["a", "b", "c"]})


def test_export_csv(tmp_path: Path, sample_df: pd.DataFrame) -> None:
    out = tmp_path / "out.csv"
    export_dataframe(sample_df, out)
    assert out.exists()
    result = pd.read_csv(out)
    pd.testing.assert_frame_equal(result, sample_df)


def test_export_xlsx(tmp_path: Path, sample_df: pd.DataFrame) -> None:
    out = tmp_path / "out.xlsx"
    export_dataframe(sample_df, out)
    assert out.exists()
    result = pd.read_excel(out)
    pd.testing.assert_frame_equal(result, sample_df)


def test_export_duckdb_default_table(tmp_path: Path, sample_df: pd.DataFrame) -> None:
    out = tmp_path / "out.duckdb"
    export_dataframe(sample_df, out)
    assert out.exists()
    with duckdb.connect(str(out)) as con:
        result = con.execute("SELECT * FROM results").fetchdf()
    pd.testing.assert_frame_equal(result, sample_df)


def test_export_duckdb_custom_table(tmp_path: Path, sample_df: pd.DataFrame) -> None:
    out = tmp_path / "out.duckdb"
    export_dataframe(sample_df, out, table_name="my_table")
    with duckdb.connect(str(out)) as con:
        result = con.execute("SELECT * FROM my_table").fetchdf()
    pd.testing.assert_frame_equal(result, sample_df)


def test_export_duckdb_replaces_existing_table(tmp_path: Path, sample_df: pd.DataFrame) -> None:
    out = tmp_path / "out.duckdb"
    export_dataframe(sample_df, out, table_name="results")
    smaller_df = sample_df.head(1)
    export_dataframe(smaller_df, out, table_name="results")
    with duckdb.connect(str(out)) as con:
        result = con.execute("SELECT * FROM results").fetchdf()
    pd.testing.assert_frame_equal(result, smaller_df)


def test_export_duckdb_blank_table_name(tmp_path: Path, sample_df: pd.DataFrame) -> None:
    with pytest.raises(ExportError):
        export_dataframe(sample_df, tmp_path / "out.duckdb", table_name="  ")


def test_export_unsupported_extension(tmp_path: Path, sample_df: pd.DataFrame) -> None:
    with pytest.raises(ExportError):
        export_dataframe(sample_df, tmp_path / "out.txt")
