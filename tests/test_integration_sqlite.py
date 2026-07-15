from sqlalchemy import text

from pyfetch2csv.db import MissingDriverError, NotASelectError, make_engine, run_query


def test_end_to_end_select_against_sqlite() -> None:
    engine = make_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE t (id INTEGER, name TEXT)"))
        conn.execute(text("INSERT INTO t VALUES (1, 'alice'), (2, 'bob')"))

    result = run_query(engine, "SELECT * FROM t ORDER BY id")
    assert result.row_count == 2
    assert list(result.dataframe["name"]) == ["alice", "bob"]


def test_dml_rejected_before_touching_engine() -> None:
    engine = make_engine("sqlite:///:memory:")
    try:
        run_query(engine, "DELETE FROM t")
        raise AssertionError("expected NotASelectError")
    except NotASelectError:
        pass


def test_missing_driver_raises_with_known_pip_package() -> None:
    try:
        make_engine("postgresql+psycopg2://user:pass@localhost/db")
        raise AssertionError("expected MissingDriverError")
    except MissingDriverError as exc:
        assert exc.module_name == "psycopg2"
        assert exc.pip_package == "psycopg2-binary"
