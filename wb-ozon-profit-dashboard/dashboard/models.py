"""Общие модели данных: одна строка = одна продажа/возврат на маркетплейсе."""

from dataclasses import dataclass
from datetime import date


@dataclass
class SaleRecord:
    marketplace: str          # "WB" | "Ozon"
    sale_date: date
    sku: str                  # артикул продавца
    name: str                 # название товара
    quantity: int             # шт; отрицательное = возврат
    revenue: float            # выручка с учётом скидок, ₽
    commission: float         # комиссия маркетплейса, ₽
    logistics: float          # логистика/доставка, ₽
    other_fees: float = 0.0   # хранение, эквайринг, прочие удержания, ₽

    @property
    def payout(self) -> float:
        """К перечислению продавцу до вычета себестоимости."""
        return self.revenue - self.commission - self.logistics - self.other_fees
