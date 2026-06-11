"""Расчёт юнит-экономики: сводка по SKU и по дням."""

from collections import defaultdict
from dataclasses import dataclass, field

from .models import SaleRecord


@dataclass
class SkuSummary:
    marketplace: str
    sku: str
    name: str
    sold: int = 0
    returned: int = 0
    revenue: float = 0.0
    commission: float = 0.0
    logistics: float = 0.0
    other_fees: float = 0.0
    cost: float = 0.0

    @property
    def payout(self) -> float:
        return self.revenue - self.commission - self.logistics - self.other_fees

    @property
    def profit(self) -> float:
        return self.payout - self.cost

    @property
    def margin_pct(self) -> float:
        return self.profit / self.revenue * 100 if self.revenue > 0 else 0.0


@dataclass
class DaySummary:
    revenue: float = 0.0
    profit: float = 0.0
    units: int = 0
    by_marketplace: dict = field(default_factory=lambda: defaultdict(float))


def summarize(records: list[SaleRecord],
              cost_prices: dict[str, float],
              default_cost_ratio: float = 0.5,
              ) -> tuple[list[SkuSummary], dict]:
    """Возвращает (сводка по SKU, сводка по дням)."""
    by_sku: dict[tuple, SkuSummary] = {}
    by_day: dict = defaultdict(DaySummary)

    for r in records:
        key = (r.marketplace, r.sku)
        s = by_sku.setdefault(key, SkuSummary(r.marketplace, r.sku, r.name))
        if r.quantity > 0:
            s.sold += r.quantity
        else:
            s.returned += -r.quantity
        s.revenue += r.revenue
        s.commission += r.commission
        s.logistics += r.logistics
        s.other_fees += r.other_fees

        unit_cost = cost_prices.get(r.sku, abs(r.revenue) * default_cost_ratio)
        cost = unit_cost * r.quantity
        s.cost += cost

        d = by_day[r.sale_date]
        d.revenue += r.revenue
        d.profit += r.payout - cost
        d.units += r.quantity
        d.by_marketplace[r.marketplace] += r.revenue

    sku_rows = sorted(by_sku.values(), key=lambda s: -s.profit)
    return sku_rows, dict(sorted(by_day.items()))
