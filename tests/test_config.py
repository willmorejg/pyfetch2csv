from pathlib import Path

from pyfetch2csv.config import AppConfig, DataSourceConfig, load_config, save_config


def test_round_trip_url_datasource(tmp_path: Path) -> None:
    cfg_path = tmp_path / "datasources.yaml"
    cfg = AppConfig(path=cfg_path)
    cfg.upsert(DataSourceConfig(name="sqlite_db", url="sqlite:///:memory:"))
    save_config(cfg)

    loaded = load_config(cfg_path)
    assert loaded.default == "sqlite_db"
    ds = loaded.get("sqlite_db")
    assert ds.url == "sqlite:///:memory:"


def test_round_trip_parts_datasource(tmp_path: Path) -> None:
    cfg_path = tmp_path / "datasources.yaml"
    cfg = AppConfig(path=cfg_path)
    cfg.upsert(
        DataSourceConfig(
            name="pg",
            drivername="postgresql+psycopg2",
            username="jim",
            password="secret",
            host="localhost",
            port=5432,
            database="analytics",
        )
    )
    save_config(cfg)

    loaded = load_config(cfg_path)
    ds = loaded.get("pg")
    url = ds.to_sqlalchemy_url()
    assert str(url).startswith("postgresql+psycopg2://")
    assert ds.host == "localhost"
    assert ds.port == 5432


def test_missing_config_file_returns_empty(tmp_path: Path) -> None:
    cfg = load_config(tmp_path / "does-not-exist.yaml")
    assert cfg.names() == []


def test_remove_and_default_reassignment(tmp_path: Path) -> None:
    cfg = AppConfig(path=tmp_path / "x.yaml")
    cfg.upsert(DataSourceConfig(name="a", url="sqlite:///:memory:"))
    cfg.upsert(DataSourceConfig(name="b", url="sqlite:///:memory:"))
    cfg.default = "a"
    cfg.remove("a")
    assert cfg.default == "b"
