from dataclasses import dataclass


@dataclass
class Review:
    review_id: str
    product_name: str
    stars: int          # 1..5
    text: str
    pros: str = ""
    cons: str = ""
    author: str = ""
