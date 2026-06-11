"""Формирование Excel-отчёта: сводка, юнит-экономика по SKU, динамика по дням."""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .margin import DaySummary, SkuSummary

HEADER_FILL = PatternFill("solid", fgColor="4F2D7F")
HEADER_FONT = Font(color="FFFFFF", bold=True)
WB_FILL = PatternFill("solid", fgColor="EDE3F7")
OZON_FILL = PatternFill("solid", fgColor="DDEBFB")
NEG_FONT = Font(color="C00000", bold=True)
THIN = Border(bottom=Side(style="thin", color="DDDDDD"))
MONEY = '#,##0 "₽"'


def _style_header(ws, ncols: int, row: int = 1):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = ws.cell(row=row + 1, column=1)


def _autosize(ws, widths: list[int]):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def write_report(sku_rows: list[SkuSummary],
                 day_rows: dict,
                 path: str | Path) -> Path:
    wb = Workbook()

    # ---- Лист 1: Сводка ----
    ws = wb.active
    ws.title = "Сводка"
    total_rev = sum(s.revenue for s in sku_rows)
    total_profit = sum(s.profit for s in sku_rows)
    total_fees = sum(s.commission + s.logistics + s.other_fees for s in sku_rows)
    kpis = [
        ("Выручка", total_rev),
        ("Удержания маркетплейсов", total_fees),
        ("Себестоимость", sum(s.cost for s in sku_rows)),
        ("Чистая прибыль", total_profit),
        ("Маржинальность", total_profit / total_rev if total_rev else 0),
        ("Продано, шт", sum(s.sold for s in sku_rows)),
        ("Возвраты, шт", sum(s.returned for s in sku_rows)),
    ]
    ws.append(["Показатель", "Значение"])
    for label, value in kpis:
        ws.append([label, value])
    _style_header(ws, 2)
    _autosize(ws, [32, 18])
    for row in ws.iter_rows(min_row=2, min_col=2, max_col=2):
        for c in row:
            c.number_format = MONEY
    ws.cell(row=6, column=2).number_format = "0.0%"
    ws.cell(row=7, column=2).number_format = "0"
    ws.cell(row=8, column=2).number_format = "0"
    if total_profit < 0:
        ws.cell(row=5, column=2).font = NEG_FONT

    # ---- Лист 2: Юнит-экономика по SKU ----
    ws2 = wb.create_sheet("По товарам")
    ws2.append(["МП", "Артикул", "Товар", "Продано", "Возвраты", "Выручка",
                "Комиссия", "Логистика", "Прочее", "Себестоимость",
                "Прибыль", "Маржа %"])
    for s in sku_rows:
        ws2.append([s.marketplace, s.sku, s.name, s.sold, s.returned,
                    round(s.revenue, 2), round(s.commission, 2),
                    round(s.logistics, 2), round(s.other_fees, 2),
                    round(s.cost, 2), round(s.profit, 2),
                    round(s.margin_pct, 1) / 100])
    _style_header(ws2, 12)
    _autosize(ws2, [8, 12, 30, 9, 9, 13, 12, 12, 10, 14, 13, 9])
    for r_idx, s in enumerate(sku_rows, start=2):
        fill = WB_FILL if s.marketplace == "WB" else OZON_FILL
        ws2.cell(row=r_idx, column=1).fill = fill
        for col in range(6, 12):
            ws2.cell(row=r_idx, column=col).number_format = MONEY
        ws2.cell(row=r_idx, column=12).number_format = "0.0%"
        if s.profit < 0:
            ws2.cell(row=r_idx, column=11).font = NEG_FONT
        for col in range(1, 13):
            ws2.cell(row=r_idx, column=col).border = THIN

    chart = BarChart()
    chart.title = "Прибыль по товарам"
    chart.height, chart.width = 9, 24
    chart.y_axis.title = "₽"
    data = Reference(ws2, min_col=11, min_row=1, max_row=len(sku_rows) + 1)
    cats = Reference(ws2, min_col=2, min_row=2, max_row=len(sku_rows) + 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    ws2.add_chart(chart, f"A{len(sku_rows) + 4}")

    # ---- Лист 3: Динамика по дням ----
    ws3 = wb.create_sheet("По дням")
    ws3.append(["Дата", "Выручка", "Прибыль", "Продано, шт", "WB ₽", "Ozon ₽"])
    for d, day in day_rows.items():
        assert isinstance(day, DaySummary)
        ws3.append([d.isoformat(), round(day.revenue, 2), round(day.profit, 2),
                    day.units,
                    round(day.by_marketplace.get("WB", 0), 2),
                    round(day.by_marketplace.get("Ozon", 0), 2)])
    _style_header(ws3, 6)
    _autosize(ws3, [12, 13, 13, 12, 13, 13])
    for row in ws3.iter_rows(min_row=2, min_col=2, max_col=6):
        for c in row:
            if c.column != 4:
                c.number_format = MONEY

    chart2 = LineChart()
    chart2.title = "Выручка и прибыль по дням"
    chart2.height, chart2.width = 9, 24
    data = Reference(ws3, min_col=2, max_col=3, min_row=1,
                     max_row=len(day_rows) + 1)
    cats = Reference(ws3, min_col=1, min_row=2, max_row=len(day_rows) + 1)
    chart2.add_data(data, titles_from_data=True)
    chart2.set_categories(cats)
    ws3.add_chart(chart2, "H2")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
