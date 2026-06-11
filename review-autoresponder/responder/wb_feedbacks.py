"""Клиент Wildberries Feedbacks API (вопросы и отзывы).

Документация: https://dev.wildberries.ru/openapi/user-communication
"""

import requests

from .models import Review

BASE_URL = "https://feedbacks-api.wildberries.ru"


class WBFeedbacks:
    def __init__(self, token: str):
        self.session = requests.Session()
        self.session.headers["Authorization"] = token

    def fetch_unanswered(self, limit: int = 100) -> list[Review]:
        resp = self.session.get(
            BASE_URL + "/api/v1/feedbacks",
            params={"isAnswered": "false", "take": limit, "skip": 0,
                    "order": "dateDesc"},
            timeout=30,
        )
        resp.raise_for_status()
        feedbacks = resp.json().get("data", {}).get("feedbacks", [])
        return [
            Review(
                review_id=f["id"],
                product_name=f.get("productDetails", {}).get("productName", ""),
                stars=int(f.get("productValuation", 0)),
                text=f.get("text", ""),
                pros=f.get("pros", ""),
                cons=f.get("cons", ""),
                author=f.get("userName", ""),
            )
            for f in feedbacks
        ]

    def post_answer(self, review_id: str, text: str) -> None:
        resp = self.session.post(
            BASE_URL + "/api/v1/feedbacks/answer",
            json={"id": review_id, "text": text},
            timeout=30,
        )
        resp.raise_for_status()
