import logging
from fastapi import FastAPI
from router.stock_router import stock_router
from fastapi.middleware.cors import CORSMiddleware
from api.router.forecast_router import forecast_router

app = FastAPI(
    title="Stock Forecasting T+1 API",
    version="1.0.0",
    description="REST API cung cấp lịch sử giá cổ phiếu, dự báo T+1 và đánh giá hiệu năng mô hình (ARIMA, XGBoost, RNN, LSTM).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stock_router)
app.include_router(forecast_router)


@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "ok"}

