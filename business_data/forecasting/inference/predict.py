import argparse
import json
from business_data.services.forecast_service import get_latest_live_forecasts


def main() -> None:
    parser = argparse.ArgumentParser(description="Tra cứu dự báo live T+1 mới nhất từ ClickHouse.")
    parser.add_argument("--symbol", default=None, help="Mã cổ phiếu cần xem dự báo (vd: AAPL)")
    args = parser.parse_args()
    records = get_latest_live_forecasts(symbol=args.symbol)
    print(json.dumps(records, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
