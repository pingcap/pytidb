import os

from sqlalchemy import create_engine
from sqlmodel import Session

from .client import TiDBClient
from .table import Table
from .utils import build_tidb_connection_url

if "LITELLM_LOCAL_MODEL_COST_MAP" not in os.environ:
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"

if "LITELLM_LOG" not in os.environ:
    os.environ["LITELLM_LOG"] = "WARNING"


__all__ = [
    "Session",
    "Table",
    "TiDBClient",
    "build_tidb_connection_url",
    "create_engine",
]
