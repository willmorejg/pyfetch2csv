"""Data source configuration: a dataclass model plus YAML persistence.

The YAML file looks like:

    default: my_postgres
    datasources:
      my_postgres:
        drivername: postgresql+psycopg2
        username: jim
        password: ""
        host: localhost
        port: 5432
        database: analytics
        query: {}
      local_sqlite:
        url: sqlite:///C:/data/local.db

A datasource may be defined either as connection *parts* (drivername,
username, password, host, port, database) or as a single raw SQLAlchemy
``url`` string. If both are present, ``url`` wins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from loguru import logger
from sqlalchemy.engine import URL

from pyfetch2csv.paths import default_config_file


class ConfigError(Exception):
    """Raised for invalid or unreadable datasource configuration."""


@dataclass
class DataSourceConfig:
    name: str
    drivername: str | None = None
    username: str | None = None
    password: str | None = None
    host: str | None = None
    port: int | None = None
    database: str | None = None
    url: str | None = None
    query: dict[str, Any] = field(default_factory=dict)

    def to_sqlalchemy_url(self) -> URL | str:
        """Build a SQLAlchemy URL (or connection string) for this datasource."""
        if self.url:
            return self.url
        if not self.drivername:
            raise ConfigError(f"Datasource '{self.name}' has neither 'url' nor 'drivername' set.")
        return URL.create(
            drivername=self.drivername,
            username=self.username or None,
            password=self.password or None,
            host=self.host or None,
            port=self.port or None,
            database=self.database or None,
            query=self.query or {},
        )

    def to_dict(self) -> dict[str, Any]:
        data = {
            "drivername": self.drivername,
            "username": self.username,
            "password": self.password,
            "host": self.host,
            "port": self.port,
            "database": self.database,
            "url": self.url,
            "query": self.query or {},
        }
        # Drop empty/None fields to keep the YAML file tidy.
        return {k: v for k, v in data.items() if v not in (None, "", {})}

    @classmethod
    def from_dict(cls, name: str, data: dict[str, Any]) -> DataSourceConfig:
        return cls(
            name=name,
            drivername=data.get("drivername"),
            username=data.get("username"),
            password=data.get("password"),
            host=data.get("host"),
            port=data.get("port"),
            database=data.get("database"),
            url=data.get("url"),
            query=data.get("query") or {},
        )


@dataclass
class AppConfig:
    path: Path
    default: str | None = None
    datasources: dict[str, DataSourceConfig] = field(default_factory=dict)

    def get(self, name: str) -> DataSourceConfig:
        try:
            return self.datasources[name]
        except KeyError as exc:
            raise ConfigError(f"No datasource named '{name}' in {self.path}") from exc

    def upsert(self, ds: DataSourceConfig) -> None:
        self.datasources[ds.name] = ds
        if self.default is None:
            self.default = ds.name

    def remove(self, name: str) -> None:
        self.datasources.pop(name, None)
        if self.default == name:
            self.default = next(iter(self.datasources), None)

    def names(self) -> list[str]:
        return sorted(self.datasources)


def load_config(path: str | Path | None = None) -> AppConfig:
    """Load datasource configuration from YAML. Missing file -> empty config."""
    p = Path(path) if path else default_config_file()

    if not p.exists():
        logger.info("Config file {} does not exist yet; starting empty.", p)
        return AppConfig(path=p)

    try:
        raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"Could not parse YAML config at {p}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError(f"Config at {p} must be a YAML mapping at the top level.")

    datasources = {
        name: DataSourceConfig.from_dict(name, entry or {})
        for name, entry in (raw.get("datasources") or {}).items()
    }
    logger.debug("Loaded {} datasource(s) from {}", len(datasources), p)
    return AppConfig(path=p, default=raw.get("default"), datasources=datasources)


def save_config(cfg: AppConfig, path: str | Path | None = None) -> Path:
    """Write the configuration back out to YAML."""
    p = Path(path) if path else cfg.path
    p.parent.mkdir(parents=True, exist_ok=True)

    raw: dict[str, Any] = {
        "default": cfg.default,
        "datasources": {name: ds.to_dict() for name, ds in cfg.datasources.items()},
    }
    p.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    logger.info("Saved config with {} datasource(s) to {}", len(cfg.datasources), p)
    return p
