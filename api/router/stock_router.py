import logging
from dotenv import load_dotenv
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from business_data.schemas.user import User
from business_data.services.auth_service import create_access_token, verify_jwt_header
from business_data.services.stock_service import (
    get_available_symbols,
    get_stocks_data,
    login_google,
    post_register_user,
    post_user_data,
)

load_dotenv()

logger = logging.getLogger(__name__)
stock_router = APIRouter()


class OauthLogin(BaseModel):
    username: str
    google_id: str


@stock_router.post("/register")
async def register(body: User):
    """Đăng ký tài khoản mới vào ClickHouse stock.users."""
    try:
        success = post_register_user(body.username, body.password)
        if not success:
            raise HTTPException(status_code=400, detail="Username already exists")
        return {"message": "User registered successfully", "username": body.username}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Register error: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@stock_router.post("/login")
async def login(body: User):
    """Xác thực tài khoản và trả về JWT access_token."""
    try:
        is_match = post_user_data(body.username, body.password)
        if not is_match:
            raise HTTPException(status_code=401, detail="Invalid username or password")

        access_token = create_access_token(body.username)
        return {"access_token": access_token, "token_type": "bearer"}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Login error: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@stock_router.post("/oauth-login")
async def oauth_login(payload: OauthLogin):
    """Xác thực Google OAuth và cấp JWT access_token."""
    is_match = login_google(payload.username, payload.google_id)
    if not is_match:
        raise HTTPException(status_code=401, detail="Invalid OAuth credentials")

    access_token = create_access_token(payload.username)
    return {"access_token": access_token, "token_type": "bearer"}


@stock_router.get("/stocks")
async def index(
    symbol: str | None = None,
    fromDate: str | None = None,
    toDate: str | None = None,
    authorization: str | None = Header(None),
):
    """Xác thực JWT và trả dữ liệu OHLCV lịch sử theo symbol và khoảng ngày."""
    username = verify_jwt_header(authorization)
    stocks = get_stocks_data(fromDate=fromDate, toDate=toDate, symbol=symbol)
    return {
        "username": username,
        "stocks": stocks,
    }


@stock_router.get("/symbols")
async def list_symbols(authorization: str | None = Header(None)):
    """Trả danh sách mã cổ phiếu hiện có trong hệ thống."""
    username = verify_jwt_header(authorization)
    return {
        "username": username,
        "symbols": get_available_symbols(),
    }

