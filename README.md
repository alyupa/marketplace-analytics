# Marketplace Analytics

Инструменты для продавцов Wildberries и Ozon на Python.

| Проект | Что делает |
|---|---|
| [wb-ozon-profit-dashboard](wb-ozon-profit-dashboard/) | Считает реальную чистую прибыль по API маркетплейсов (комиссии, логистика, возвраты, себестоимость) и строит Excel-отчёт с юнит-экономикой по SKU и графиками |
| [review-autoresponder](review-autoresponder/) | Автоматически отвечает на отзывы WB нейросетью (YandexGPT), негатив отправляет на согласование в Telegram вместо публикации |

У обоих проектов есть демо-режим без ключей API:

```bash
python -m dashboard --demo    # из каталога wb-ozon-profit-dashboard
python -m responder --demo    # из каталога review-autoresponder
```

Пример готового отчёта: [dashboard_demo.xlsx](wb-ozon-profit-dashboard/output/dashboard_demo.xlsx).

Подробности — в README каждого проекта. Делаю похожие инструменты под заказ:
интеграции WB/Ozon/Яндекс Маркет, выгрузки в Excel/Google Sheets, Telegram-боты.
