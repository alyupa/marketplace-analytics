"""Генерация ответа на отзыв: YandexGPT, GigaChat или шаблоны без нейросети."""

import random

import requests

from .models import Review

SYSTEM_PROMPT = (
    "Ты — вежливый представитель магазина «{shop_name}» на маркетплейсе. "
    "Напиши короткий (2–4 предложения) ответ на отзыв покупателя на русском языке. "
    "Поблагодари за отзыв, обратись по имени, если оно есть. Если отзыв позитивный — "
    "порадуйся и пригласи за новыми покупками. Если упомянуты недостатки — извинись, "
    "не спорь с покупателем и предложи написать в чат магазина для решения вопроса. "
    "Не обещай компенсаций. Не используй смайлики чаще одного раза. "
    "Закончи подписью: {signature}"
)


def _review_as_text(r: Review) -> str:
    parts = [f"Товар: {r.product_name}", f"Оценка: {r.stars}/5"]
    if r.author:
        parts.append(f"Имя покупателя: {r.author}")
    if r.text:
        parts.append(f"Отзыв: {r.text}")
    if r.pros:
        parts.append(f"Достоинства: {r.pros}")
    if r.cons:
        parts.append(f"Недостатки: {r.cons}")
    return "\n".join(parts)


class YandexGPT:
    URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

    def __init__(self, api_key: str, folder_id: str, shop_name: str, signature: str):
        self.api_key = api_key
        self.folder_id = folder_id
        self.system = SYSTEM_PROMPT.format(shop_name=shop_name, signature=signature)

    def reply(self, review: Review) -> str:
        resp = requests.post(
            self.URL,
            headers={"Authorization": f"Api-Key {self.api_key}"},
            json={
                "modelUri": f"gpt://{self.folder_id}/yandexgpt-lite/latest",
                "completionOptions": {"temperature": 0.4, "maxTokens": 300},
                "messages": [
                    {"role": "system", "text": self.system},
                    {"role": "user", "text": _review_as_text(review)},
                ],
            },
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["result"]["alternatives"][0]["message"]["text"].strip()


class GigaChat:
    """Каркас под GigaChat API (OAuth + completions) — подключается аналогично."""

    def __init__(self, auth_key: str, shop_name: str, signature: str):
        raise NotImplementedError(
            "Подключается под заказ: OAuth-токен НБ Сбера + /chat/completions")


class TemplateReplier:
    """Бесплатный режим без нейросети: вариативные шаблоны по оценке."""

    POSITIVE = [
        "{name}, спасибо за тёплый отзыв о товаре «{product}»! Нам очень приятно, "
        "что покупка вам понравилась. Будем рады видеть вас снова! {signature}",
        "{name}, благодарим за высокую оценку «{product}»! Отзывы покупателей — "
        "лучшая награда для нас. Заглядывайте за новинками! {signature}",
    ]
    NEUTRAL = [
        "{name}, спасибо за честный отзыв о товаре «{product}». Нам жаль, что "
        "впечатление оказалось неоднозначным — напишите нам в чат магазина, "
        "постараемся помочь. {signature}",
    ]

    def __init__(self, shop_name: str, signature: str):
        self.signature = signature
        self.rng = random.Random()

    def reply(self, review: Review) -> str:
        pool = self.POSITIVE if review.stars >= 4 else self.NEUTRAL
        name = review.author or "Здравствуйте"
        return self.rng.choice(pool).format(
            name=name, product=review.product_name, signature=self.signature)


def make_replier(cfg: dict):
    shop = cfg.get("shop", {})
    shop_name = shop.get("name", "наш магазин")
    signature = shop.get("signature", "С уважением, {shop_name}").format(
        shop_name=shop_name)
    llm_cfg = cfg.get("llm", {})
    provider = llm_cfg.get("provider", "template")
    if provider == "yandexgpt":
        y = llm_cfg["yandexgpt"]
        return YandexGPT(y["api_key"], y["folder_id"], shop_name, signature)
    if provider == "gigachat":
        return GigaChat(llm_cfg["gigachat"]["auth_key"], shop_name, signature)
    return TemplateReplier(shop_name, signature)
