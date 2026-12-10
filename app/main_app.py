import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

try:
    from router.stock_router import stock_router
except ImportError:
    from app.router.stock_router import stock_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="Stock Web App", version="1.0.0")

app.include_router(stock_router)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

logger.info("FastAPI Web App started")
