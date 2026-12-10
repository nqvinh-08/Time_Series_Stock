import logging
import os
from pathlib import Path
from urllib.parse import urlencode

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

logger = logging.getLogger(__name__)
load_dotenv()

VIEWS_DIR = Path(__file__).resolve().parent.parent / "views"
stock_router = APIRouter()
templates = Jinja2Templates(directory=str(VIEWS_DIR))

API_URL = (os.getenv("API_URL") or "http://localhost:8001").rstrip("/")
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")


def _auth_header(request: Request) -> dict[str, str]:
    token = request.cookies.get("access_token")
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def _to_json_response(resp: httpx.Response) -> JSONResponse:
    try:
        content = resp.json()
    except ValueError:
        content = {"detail": resp.text or "Upstream error"}
    return JSONResponse(status_code=resp.status_code, content=content)


@stock_router.get("/register")
async def register_page(request: Request):
    """Hiển thị trang đăng ký."""
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"error": None},
    )


@stock_router.post("/register")
async def register(request: Request):
    """Gửi yêu cầu đăng ký tài khoản sang API backend."""
    form = await request.form()
    username = form.get("username")
    password = form.get("password")

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                f"{API_URL}/register",
                json={"username": username, "password": password},
            )
    except httpx.RequestError as exc:
        logger.error("Register API connection error: %s", exc)
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Không kết nối được tới máy chủ API."},
            status_code=502,
        )

    if response.status_code != 200:
        detail = "Đăng ký thất bại."
        try:
            detail = response.json().get("detail", detail)
        except ValueError:
            pass
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": detail},
            status_code=response.status_code,
        )

    return RedirectResponse("/login", status_code=303)


@stock_router.get("/login")
async def login_page(request: Request):
    """Hiển thị trang đăng nhập."""
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": None},
    )


@stock_router.post("/login")
async def login(request: Request):
    """Xác thực đăng nhập qua API và lưu JWT vào HttpOnly cookie."""
    form = await request.form()
    username = form.get("username")
    password = form.get("password")

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                f"{API_URL}/login",
                json={"username": username, "password": password},
            )
    except httpx.RequestError as exc:
        logger.error("Login API connection error: %s", exc)
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Không kết nối được tới máy chủ API."},
            status_code=502,
        )

    if response.status_code != 200:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Sai tên đăng nhập hoặc mật khẩu."},
            status_code=401,
        )

    token = response.json()["access_token"]
    res = RedirectResponse("/", status_code=303)
    res.set_cookie(key="access_token", value=token, httponly=True, samesite="lax")
    return res


@stock_router.get("/login/google")
async def login_google():
    """Chuyển hướng người dùng sang trang xác thực OAuth2 của Google."""
    query = urlencode(
        {
            "client_id": GOOGLE_CLIENT_ID,
            "response_type": "code",
            "scope": "openid email profile",
            "redirect_uri": GOOGLE_REDIRECT_URI,
        }
    )
    return RedirectResponse(f"https://accounts.google.com/o/oauth2/v2/auth?{query}")


@stock_router.get("/auth/google/callback")
async def callback(code: str):
    """Nhận authorization code từ Google, xác thực qua API và lưu JWT cookie."""
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            token_response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": GOOGLE_CLIENT_ID,
                    "client_secret": GOOGLE_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": GOOGLE_REDIRECT_URI,
                },
            )
            if token_response.status_code != 200:
                return RedirectResponse("/login", status_code=303)

            google_token = token_response.json()["access_token"]
            user_response = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {google_token}"},
            )
            if user_response.status_code != 200:
                return RedirectResponse("/login", status_code=303)

            user_info = user_response.json()
            response = await client.post(
                f"{API_URL}/oauth-login",
                json={
                    "username": user_info.get("email"),
                    "google_id": user_info.get("sub"),
                },
            )
            if response.status_code != 200:
                return RedirectResponse("/login", status_code=303)

            token = response.json()["access_token"]
            res = RedirectResponse("/", status_code=303)
            res.set_cookie(key="access_token", value=token, httponly=True, samesite="lax")
            return res
    except httpx.RequestError as exc:
        logger.error("Google OAuth error: %s", exc, exc_info=True)
        return RedirectResponse("/login", status_code=303)


@stock_router.get("/")
async def index(request: Request):
    """Hiển thị dashboard chính; kiểm tra cookie đăng nhập trước khi render."""
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse("/login", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={},
    )


@stock_router.get("/logout")
async def logout():
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie("access_token")
    return response


@stock_router.get("/proxy/symbols")
async def proxy_symbols(request: Request):
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{API_URL}/symbols", headers=_auth_header(request))
        return _to_json_response(resp)
    except httpx.RequestError as exc:
        return JSONResponse(status_code=502, content={"detail": str(exc)})


@stock_router.get("/proxy/stocks")
async def proxy_stocks(
    request: Request,
    symbol: str | None = None,
    fromDate: str | None = None,
    toDate: str | None = None,
):
    params = {k: v for k, v in {"symbol": symbol, "fromDate": fromDate, "toDate": toDate}.items() if v}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(f"{API_URL}/stocks", params=params, headers=_auth_header(request))
        return _to_json_response(resp)
    except httpx.RequestError as exc:
        return JSONResponse(status_code=502, content={"detail": str(exc)})


@stock_router.get("/proxy/forecasts/live")
async def proxy_live_forecasts(request: Request, symbol: str | None = None):
    params = {"symbol": symbol} if symbol else {}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(f"{API_URL}/forecasts/live", params=params, headers=_auth_header(request))
        return _to_json_response(resp)
    except httpx.RequestError as exc:
        return JSONResponse(status_code=502, content={"detail": str(exc)})


@stock_router.get("/proxy/forecasts/comparison")
async def proxy_comparison(request: Request, symbol: str | None = None):
    params = {"symbol": symbol} if symbol else {}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(f"{API_URL}/forecasts/comparison", params=params, headers=_auth_header(request))
        return _to_json_response(resp)
    except httpx.RequestError as exc:
        return JSONResponse(status_code=502, content={"detail": str(exc)})


@stock_router.get("/proxy/forecasts/backtest/{symbol}")
async def proxy_backtest(request: Request, symbol: str, model_name: str = "xgboost"):
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.get(
                f"{API_URL}/forecasts/backtest/{symbol}",
                params={"model_name": model_name},
                headers=_auth_header(request),
            )
        return _to_json_response(resp)
    except httpx.RequestError as exc:
        return JSONResponse(status_code=502, content={"detail": str(exc)})


@stock_router.post("/proxy/forecasts/run")
async def proxy_run_forecast(request: Request):
    try:
        payload = await request.json()
    except ValueError:
        payload = {}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                f"{API_URL}/forecasts/run",
                json=payload,
                headers=_auth_header(request),
            )
        return _to_json_response(resp)
    except httpx.RequestError as exc:
        return JSONResponse(status_code=502, content={"detail": str(exc)})