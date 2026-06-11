"""Точка входа.

Демо-режим (без ключей, ответы по шаблонам):
    python -m responder --demo

Боевой режим:
    python -m responder --config config.yaml          # опубликовать ответы
    python -m responder --config config.yaml --dry-run # показать, не публикуя
"""

import argparse
import sys
from pathlib import Path

import yaml

from .llm import TemplateReplier, make_replier
from .telegram_notify import ConsoleNotifier, TelegramNotifier


def main() -> None:
    parser = argparse.ArgumentParser(description="WB review auto-responder")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--dry-run", action="store_true",
                        help="сгенерировать ответы, но не публиковать")
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    if args.demo:
        from .demo import DEMO_REVIEWS
        reviews = DEMO_REVIEWS
        replier = TemplateReplier("Демо-магазин", "С заботой, команда Демо-магазина")
        notifier = ConsoleNotifier()
        escalate_below, max_replies, wb = 4, 50, None
    else:
        cfg_path = Path(args.config)
        if not cfg_path.exists():
            sys.exit(f"Нет файла {cfg_path}. Скопируйте config.example.yaml, "
                     f"либо запустите с --demo.")
        cfg = yaml.safe_load(cfg_path.read_text())
        from .wb_feedbacks import WBFeedbacks
        wb = WBFeedbacks(cfg["wildberries"]["token"])
        reviews = wb.fetch_unanswered()
        replier = make_replier(cfg)
        tg = cfg.get("telegram", {})
        notifier = (TelegramNotifier(tg["bot_token"], tg["chat_id"])
                    if tg.get("bot_token") else ConsoleNotifier())
        rules = cfg.get("rules", {})
        escalate_below = rules.get("escalate_below_stars", 4)
        max_replies = rules.get("max_replies_per_run", 50)

    print(f"Неотвеченных отзывов: {len(reviews)}\n")
    published = 0
    for review in reviews:
        reply = replier.reply(review)
        stars = "★" * review.stars + "☆" * (5 - review.stars)
        print(f"{stars}  «{review.product_name}» — {review.author or 'без имени'}")
        print(f"  Отзыв: {review.text or review.cons}")
        print(f"  Ответ: {reply}")
        if review.stars < escalate_below:
            notifier.notify_negative(review, reply)
        elif published < max_replies:
            if wb is not None and not args.dry_run:
                wb.post_answer(review.review_id, reply)
                print("  Опубликован.")
            published += 1
        print()
    print(f"Итого: опубликовано {published}, "
          f"на согласовании {sum(1 for r in reviews if r.stars < escalate_below)}.")


if __name__ == "__main__":
    main()
