import pytest

from pyfetch2csv.db import NotASelectError, validate_select_only


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM foo",
        "select id, name from foo where id = 1;",
        "WITH cte AS (SELECT 1 AS x) SELECT * FROM cte",
        "  \n  SELECT 1  ",
        "-- a comment\nSELECT 1",
    ],
)
def test_valid_select_statements_pass(sql: str) -> None:
    cleaned = validate_select_only(sql)
    assert cleaned.strip()


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "   ",
        "INSERT INTO foo VALUES (1)",
        "UPDATE foo SET x = 1",
        "DELETE FROM foo",
        "DROP TABLE foo",
        "CREATE TABLE foo (id int)",
        "SELECT * FROM foo; DROP TABLE foo;",
        "SELECT * FROM foo; SELECT * FROM bar;",
        "EXEC sp_who",
        "WITH cte AS (INSERT INTO foo VALUES (1) RETURNING *) SELECT * FROM cte",
        "not even sql",
    ],
)
def test_invalid_statements_rejected(sql: str) -> None:
    with pytest.raises(NotASelectError):
        validate_select_only(sql)
