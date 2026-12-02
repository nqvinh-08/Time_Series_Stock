import os
import clickhouse_connect
from dotenv import load_dotenv

load_dotenv()

_client = None

def get_client():
    global _client

    if _client is None:
        _client = clickhouse_connect.get_client(
            host=os.getenv("CH_HOST"),
            port=int(os.getenv("CH_PORT")),
            username=os.getenv("CH_USER"),
            password=os.getenv("CH_PASS"),
            database=os.getenv("CH_DATABASE"),
        )

    return _client
