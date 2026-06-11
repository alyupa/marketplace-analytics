"""Уведомления о негативных отзывах в Telegram продавца."""

import requests

from .models import Review


class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str):
        self.url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        self.chat_id = chat_id

    def notify_negative(self, review: Review, draft_reply: str) -> None:
        stars = "★" * review.stars + "☆" * (5 - review.stars)
        text = (
            f"⚠️ <b>Негативный отзыв {stars}</b>\n"
            f"<b>Товар:</b> {review.product_name}\n"
            f"<b>Покупатель:</b> {review.author or '—'}\n"
            f"<b>Отзыв:</b> {review.text or '—'}\n"
            f"<b>Недостатки:</b> {review.cons or '—'}\n\n"
            f"<i>Черновик ответа:</i>\n{draft_reply}\n\n"
            f"Ответ НЕ опубликован — требуется ваше решение."
        )
        requests.post(self.url, json={
            "chat_id": self.chat_id, "text": text, "parse_mode": "HTML",
        }, timeout=30).raise_for_status()


class ConsoleNotifier:
    """Заглушка, если Telegram не настроен: печатает в консоль."""

    def notify_negative(self, review: Review, draft_reply: str) -> None:
        print(f"  [ЭСКАЛАЦИЯ] {review.stars}★ «{review.product_name}» — "
              f"отправлено на согласование, авто-ответ не опубликован.")
