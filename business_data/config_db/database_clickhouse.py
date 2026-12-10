import os
import clickhouse_connect
from dotenv import load_dotenv

load_dotenv()

_client = None


def get_client():
    """Create or return a cached ClickHouse client using standardized CH_* env vars."""
    global _client

    if _client is None:
        host = os.getenv("CH_HOST") or "localhost"
        port = int(os.getenv("CH_PORT") or "8123")
        username = os.getenv("CH_USER") or "default"
        password = os.getenv("CH_PASSWORD") or ""
        database = os.getenv("CH_DATABASE") or "stock"
        _client = clickhouse_connect.get_client(
            host=host,
            port=port,
            username=username,
            password=password,
            database=database,
        )

    return _client
