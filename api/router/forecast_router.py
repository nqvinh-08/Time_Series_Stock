import os
import jwt
from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Query
from pydantic import BaseModel

from business_data.forecasting.pipeline import run_forecasting_pipeline
from business_data.services.forecast_service import (
    get_backtest_series,
    get_latest_live_forecasts,
    get_model_comparison,
)

load_dotenv()

forecast_router = APIRouter(prefix="/forecasts", tags=["Forecasting"])


def _verify_jwt(authorization: str | None) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    token = authorization.replace("Bearer ", "").strip()
    secret = os.getenv("JWT_SECRET", "dev-secret-change-me")
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return payload["username"]
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from exc


class ForecastRunRequest(BaseModel):
    symbols: list[str] | None = None
    model_names: list[str] | None = None


@forecast_router.get("/live")
async def live_forecasts(
    symbol: str | None = Query(default=None, description="Mã cổ phiếu, ví dụ AAPL"),
    authorization: str | None = Header(default=None),
):
    username = _verify_jwt(authorization)
    return {
        "username": username,
        "forecasts": get_latest_live_forecasts(symbol=symbol),
    }


@forecast_router.get("/comparison")
async def model_comparison(
    symbol: str | None = Query(default=None),
    prediction_type: str = Query(default="backtest", pattern="^(backtest|live)$"),
    authorization: str | None = Header(default=None),
):
    username = _verify_jwt(authorization)
    return {
        "username": username,
        "comparison": get_model_comparison(symbol=symbol, prediction_type=prediction_type),
    }


@forecast_router.get("/backtest/{symbol}")
async def backtest_chart(
    symbol: str,
    model_name: str = Query(default="xgboost"),
    authorization: str | None = Header(default=None),
):
    username = _verify_jwt(authorization)
    return {
        "username": username,
        "symbol": symbol.upper(),
        "model_name": model_name,
        "series": get_backtest_series(symbol=symbol, model_name=model_name),
    }


@forecast_router.post("/run")
async def trigger_forecast_run(
    body: ForecastRunRequest,
    background_tasks: BackgroundTasks,
    authorization: str | None = Header(default=None),
):
    username = _verify_jwt(authorization)
    background_tasks.add_task(
        run_forecasting_pipeline,
        symbols=body.symbols,
        model_names=body.model_names,
    )
    return {
        "username": username,
        "status": "scheduled",
        "message": "Pipeline huấn luyện & dự báo T+1 đã được đưa vào hàng đợi nền.",
    }
