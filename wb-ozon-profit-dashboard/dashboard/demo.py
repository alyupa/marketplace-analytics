"""Генератор реалистичных демо-данных — отчёт можно показать без ключей API."""

import random
from datetime import date, timedelta

from .models import SaleRecord

PRODUCTS = [
    ("ART-001", "Футболка oversize хлопок", 890, 450),
    ("ART-002", "Худи с капюшоном флис", 2390, 1200),
    ("ART-003", "Носки набор 5 пар", 490, 180),
    ("ART-004", "Шапка бини акрил", 690, 260),
    ("ART-005", "Рюкзак городской 20л", 1990, 950),
    ("ART-006", "Термокружка 450мл", 1190, 520),
]


def generate(days: int = 30, seed: int = 42) -> tuple[list[SaleRecord], dict[str, float]]:
    rng = random.Random(seed)
    records = []
    today = date.today()
    for day_offset in range(days):
        d = today - timedelta(days=day_offset)
        for marketplace, comm_rate, log_cost in (("WB", 0.23, 55), ("Ozon", 0.19, 70)):
            for sku, name, price, _ in PRODUCTS:
                sold = rng.randint(0, 6)
                for _ in range(sold):
                    revenue = price * rng.uniform(0.92, 1.0)
                    records.append(SaleRecord(
                        marketplace=marketplace, sale_date=d, sku=sku, name=name,
                        quantity=1, revenue=round(revenue, 2),
                        commission=round(revenue * comm_rate, 2),
                        logistics=round(log_cost * rng.uniform(0.8, 1.2), 2),
                        other_fees=round(revenue * 0.015, 2),
                    ))
                # ~7% возвратов
                if sold and rng.random() < 0.07:
                    revenue = price * rng.uniform(0.92, 1.0)
                    records.append(SaleRecord(
                        marketplace=marketplace, sale_date=d, sku=sku, name=name,
                        quantity=-1, revenue=round(-revenue, 2),
                        commission=round(-revenue * comm_rate, 2),
                        logistics=round(log_cost * 1.5, 2),  # обратная логистика
                    ))
    cost_prices = {sku: float(cost) for sku, _, _, cost in PRODUCTS}
    return records, cost_prices
