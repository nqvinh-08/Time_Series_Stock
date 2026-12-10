import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

try:
    from router.stock_router import stock_router
    from router.forecast_router import forecast_router
except ImportError:
    from api.router.stock_router import stock_router
    from api.router.forecast_router import forecast_router

app = FastAPI(
    title="Stock Forecasting T+1 API",
    version="1.0.0",
    description="REST API cung cấp lịch sử giá cổ phiếu, dự báo T+1 và đánh giá hiệu năng mô hình (ARIMA, XGBoost, RNN, LSTM).",
)

cors_origins_env = os.getenv("CORS_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000")
allowed_origins = [o.strip() for o in cors_origins_env.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stock_router)
app.include_router(forecast_router)


@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "ok"}

