"""Runtime configuration helpers."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    operations_store: Path
    data_root: Path
    wra_base_url: str
    wra_api_url: str
    wra_open_data_api_url: str
    wra_api_key: str
    cwa_api_key: str
    cwa_rest_api_url: str
    cwa_open_data_file_api_url: str
    cwa_history_api_url: str
    cwa_history_data_api_url: str

    @property
    def research_root(self) -> Path:
        """Compatibility alias for integrations not yet using ``data_root``."""

        return self.data_root


def _env(name: str, default: str) -> str:
    """Read a variable and treat a blank value as unset."""

    return os.getenv(name, "").strip() or default


def get_settings() -> Settings:
    return Settings(
        operations_store=Path(
            _env(
                "MINXIONGHYDROCAST_OPERATIONS_STORE",
                "data/processed/operations",
            )
        ),
        data_root=Path(
            os.getenv("MINXIONGHYDROCAST_DATA_ROOT")
            or os.getenv("MINXIONGHYDROCAST_RESEARCH_ROOT")
            or "~/.local/share/minxiong-hydrocast-data"
        ).expanduser(),
        wra_base_url=_env("WRA_BASE_URL", "https://fhy.wra.gov.tw/fhyv2"),
        wra_api_url=_env("WRA_API_URL", "https://fhy.wra.gov.tw/OpenApiv3"),
        wra_open_data_api_url=_env(
            "WRA_OPEN_DATA_API_URL",
            "https://opendata.wra.gov.tw/api/v2",
        ),
        wra_api_key=os.getenv("WRA_API_KEY", ""),
        cwa_api_key=os.getenv("CWA_API_KEY", ""),
        cwa_rest_api_url=_env(
            "CWA_REST_API_URL",
            "https://opendata.cwa.gov.tw/api/v1/rest/datastore",
        ),
        cwa_open_data_file_api_url=_env(
            "CWA_OPEN_DATA_FILE_API_URL",
            "https://opendata.cwa.gov.tw/fileapi/v1/opendataapi",
        ),
        cwa_history_api_url=_env(
            "CWA_HISTORY_API_URL",
            "https://opendata.cwa.gov.tw/historyapi/v1/getMetadata",
        ),
        cwa_history_data_api_url=_env(
            "CWA_HISTORY_DATA_API_URL",
            "https://opendata.cwa.gov.tw/historyapi/v1/getData",
        ),
    )
