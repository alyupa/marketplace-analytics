"""Клиент Wildberries Statistics API.

Документация: https://dev.wildberries.ru/openapi/api-information
Лимиты статистики: 1 запрос/мин на метод — клиент сам ждёт при 429.
"""

import time
from datetime import date, datetime, timedelta

import requests

from .models import SaleRecord

BASE_URL = "https://statistics-api.wildberries.ru"


class WBClient:
    def __init__(self, token: str):
        self.session = requests.Session()
        self.session.headers["Authorization"] = token

    def _get(self, path: str, params: dict) -> list[dict]:
        for _ in range(5):
            resp = self.session.get(BASE_URL + path, params=params, timeout=60)
            if resp.status_code == 429:
                time.sleep(65)
                continue
            resp.raise_for_status()
            return resp.json() or []
        raise RuntimeError(f"WB API: превышены попытки для {path}")

    def fetch_sales(self, days: int) -> list[SaleRecord]:
        date_from = (date.today() - timedelta(days=days)).isoformat()
        rows = self._get("/api/v1/supplier/sales", {"dateFrom": date_from})
        records = []
        for r in rows:
            qty = 1 if r.get("saleID", "").startswith("S") else -1
            price = float(r.get("priceWithDisc", 0)) * qty
            for_pay = float(r.get("forPay", 0)) * qty
            records.append(SaleRecord(
                marketplace="WB",
                sale_date=datetime.fromisoformat(r["date"]).date(),
                sku=r.get("supplierArticle", ""),
                name=r.get("subject", ""),
                quantity=qty,
                revenue=price,
                # WB в продажах отдаёт сразу сумму к перечислению; раскладку
                # по комиссии/логистике даёт только финотчёт, поэтому здесь
                # комиссия = выручка - forPay, логистика уточняется отчётом.
                commission=price - for_pay,
                logistics=0.0,
            ))
        return records

    def fetch_finance_details(self, days: int) -> list[dict]:
        """Финотчёт reportDetailByPeriod — точная раскладка удержаний."""
        date_to = date.today().isoformat()
        date_from = (date.today() - timedelta(days=days)).isoformat()
        return self._get("/api/v5/supplier/reportDetailByPeriod", {
            "dateFrom": date_from, "dateTo": date_to, "limit": 100000, "rrdid": 0,
        })
