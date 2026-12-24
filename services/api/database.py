import os
from pathlib import Path

from dotenv import dotenv_values
import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[2]


def connect():
    settings = dotenv_values(ROOT / ".env")
    url = os.environ.get("DATABASE_URL", settings.get("DATABASE_URL"))
    if not url:
        raise RuntimeError("DATABASE_URL is not configured.")
    return psycopg.connect(url, row_factory=dict_row)
