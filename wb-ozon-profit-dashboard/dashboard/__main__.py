"""Точка входа.

Демо-режим (без ключей API):
    python -m dashboard --demo

Боевой режим (нужен config.yaml с токенами):
    python -m dashboard --config config.yaml
"""

import argparse
import sys
from pathlib import Path

import yaml

from .excel_report import write_report
from .margin import summarize


def main() -> None:
    parser = argparse.ArgumentParser(description="WB/Ozon profit dashboard")
    parser.add_argument("--demo", action="store_true",
                        help="сгенерировать отчёт на демо-данных, без API")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--days", type=int, default=None)
    parser.add_argument("--out", default=None, help="путь к xlsx")
    args = parser.parse_args()

    if args.demo:
        from .demo import generate
        records, cost_prices = generate(days=args.days or 30)
        default_ratio = 0.5
        out = args.out or "output/dashboard_demo.xlsx"
    else:
        cfg_path = Path(args.config)
        if not cfg_path.exists():
            sys.exit(f"Нет файла {cfg_path}. Скопируйте config.example.yaml "
                     f"в config.yaml и заполните токены, либо запустите с --demo.")
        cfg = yaml.safe_load(cfg_path.read_text())
        days = args.days or cfg.get("report", {}).get("days", 30)
        records = []
        if token := cfg.get("wildberries", {}).get("token"):
            from .wb_client import WBClient
            print("Загружаю продажи Wildberries…")
            records += WBClient(token).fetch_sales(days)
        if (ozon := cfg.get("ozon", {})) and ozon.get("api_key"):
            from .ozon_client import OzonClient
            print("Загружаю транзакции Ozon…")
            records += OzonClient(str(ozon["client_id"]), ozon["api_key"]).fetch_sales(days)
        report_cfg = cfg.get("report", {})
        cost_prices = {str(k): float(v)
                       for k, v in (report_cfg.get("cost_prices") or {}).items()}
        default_ratio = report_cfg.get("default_cost_ratio", 0.5)
        out = args.out or cfg.get("output", {}).get("excel", "output/dashboard.xlsx")

    if not records:
        sys.exit("Нет данных за период.")

    sku_rows, day_rows = summarize(records, cost_prices, default_ratio)
    path = write_report(sku_rows, day_rows, out)
    total_profit = sum(s.profit for s in sku_rows)
    print(f"Записей обработано: {len(records)}")
    print(f"Чистая прибыль за период: {total_profit:,.0f} ₽".replace(",", " "))
    print(f"Отчёт: {path.resolve()}")


if __name__ == "__main__":
    main()
