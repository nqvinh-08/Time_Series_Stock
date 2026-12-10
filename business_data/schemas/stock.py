from datetime import date
from pydantic import BaseModel


class Stock(BaseModel):
    symbol: str
    date: date
    open: float
    high: float
    low: float
    close: float
    adj_close: float
    volume: int
