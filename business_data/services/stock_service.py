import logging
from passlib.context import CryptContext
from business_data.config_db.database_clickhouse import get_client

pwd_context = CryptContext(schemes=["argon2", "bcrypt"], deprecated="auto")

logger = logging.getLogger(__name__)


def post_register_user(username: str, password: str) -> bool:
    """Register a new user in stock.users. Returns False if username already exists."""
    client = get_client()
    result = client.query(
        "SELECT username FROM stock.users FINAL WHERE username = %(username)s LIMIT 1",
        parameters={"username": username},
    )
    if result.result_rows:
        return False

    hash_password = pwd_context.hash(password)
    client.insert(
        "stock.users",
        [[username, hash_password, ""]],
        column_names=["username", "password_hash", "google_id"],
    )
    return True


def post_user_data(username: str, password: str) -> bool:
    """Verify username and password against stock.users."""
    client = get_client()
    result = client.query(
        "SELECT username, password_hash FROM stock.users FINAL WHERE username = %(username)s LIMIT 1",
        parameters={"username": username},
    )
    if not result.result_rows:
        return False

    password_hash = result.result_rows[0][1]
    if not password_hash:
        return False

    return pwd_context.verify(password, password_hash)


def login_google(username: str, google_id: str) -> bool:
    """Authenticate or auto-register a Google OAuth user in stock.users."""
    if not username or not google_id:
        return False

    client = get_client()
    result = client.query(
        "SELECT password_hash, google_id FROM stock.users FINAL WHERE username = %(username)s LIMIT 1",
        parameters={"username": username},
    )
    if result.result_rows:
        existing_hash, existing_google_id = result.result_rows[0]
        if existing_google_id:
            return existing_google_id == google_id
        # Link Google ID to an existing password account
        client.insert(
            "stock.users",
            [[username, existing_hash or "", google_id]],
            column_names=["username", "password_hash", "google_id"],
        )
        return True

    client.insert(
        "stock.users",
        [[username, "", google_id]],
        column_names=["username", "password_hash", "google_id"],
    )
    return True


def get_stocks_data(
    fromDate: str | None = None,
    toDate: str | None = None,
    symbol: str | None = None,
) -> list[dict]:
    """Fetch OHLCV stock history from stock.raw_stocks using parameterized filters."""
    client = get_client()
    where_clauses: list[str] = []
    params: dict = {}

    if symbol:
        where_clauses.append("symbol = %(symbol)s")
        params["symbol"] = symbol.upper()
    if fromDate:
        where_clauses.append("date >= toDate(%(from_date)s)")
        params["from_date"] = fromDate
    if toDate:
        where_clauses.append("date <= toDate(%(to_date)s)")
        params["to_date"] = toDate

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
    query = f"""
        SELECT
            symbol,
            toString(date) AS date,
            open,
            high,
            low,
            close,
            adj_close,
            volume
        FROM stock.raw_stocks FINAL
        {where_sql}
        ORDER BY symbol ASC, date ASC
    """
    result = client.query(query, parameters=params)
    return [dict(zip(result.column_names, row)) for row in result.result_rows]


def get_available_symbols() -> list[str]:
    """Lấy danh sách mã cổ phiếu đang có trong kho dữ liệu."""
    client = get_client()
    rows = client.query("SELECT DISTINCT symbol FROM stock.raw_stocks ORDER BY symbol").result_rows
    return [r[0] for r in rows]
