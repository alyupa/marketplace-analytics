"""Клиент Ozon Seller API.

Документация: https://docs.ozon.ru/api/seller/
Авторизация: заголовки Client-Id и Api-Key.
"""

from datetime import datetime, timedelta

import requests

from .models import SaleRecord

BASE_URL = "https://api-seller.ozon.ru"


class OzonClient:
    def __init__(self, client_id: str, api_key: str):
        self.session = requests.Session()
        self.session.headers.update({
            "Client-Id": client_id,
            "Api-Key": api_key,
        })

    def _post(self, path: str, payload: dict) -> dict:
        resp = self.session.post(BASE_URL + path, json=payload, timeout=60)
        resp.raise_for_status()
        return resp.json()

    def fetch_sales(self, days: int) -> list[SaleRecord]:
        """Продажи и возвраты из списка финансовых транзакций."""
        date_to = datetime.now()
        date_from = date_to - timedelta(days=days)
        records: list[SaleRecord] = []
        page = 1
        while True:
            data = self._post("/v3/finance/transaction/list", {
                "filter": {
                    "date": {
                        "from": date_from.strftime("%Y-%m-%dT00:00:00.000Z"),
                        "to": date_to.strftime("%Y-%m-%dT23:59:59.999Z"),
                    },
                    "transaction_type": "all",
                },
                "page": page,
                "page_size": 1000,
            })
            result = data.get("result", {})
            for op in result.get("operations", []):
                if op.get("type") not in ("orders", "returns"):
                    continue
                items = op.get("items") or [{}]
                sign = 1 if op["type"] == "orders" else -1
                services = sum(abs(float(s.get("price", 0)))
                               for s in op.get("services", []))
                for item in items:
                    records.append(SaleRecord(
                        marketplace="Ozon",
                        sale_date=datetime.fromisoformat(
                            op["operation_date"].replace("Z", "+00:00")).date(),
                        sku=str(item.get("sku", "")),
                        name=item.get("name", ""),
                        quantity=sign,
                        revenue=float(op.get("accruals_for_sale", 0)),
                        commission=abs(float(op.get("sale_commission", 0))),
                        logistics=services / max(len(items), 1),
                    ))
            if page >= result.get("page_count", 1):
                break
            page += 1
        return records
