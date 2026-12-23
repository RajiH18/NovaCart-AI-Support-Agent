import json
import re

from app.config import settings


POLICY_PATH = (
    settings.BASE_DIR / "data" / "store_policies.json"
)


def search_policies(query: str) -> list:
    with open(POLICY_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    query = query.lower()
    results = []

    for policy in data["policies"]:
        score = sum(
            bool(
                re.search(
                    r"\b" + re.escape(keyword) + r"\b",
                    query
                )
            )
            for keyword in policy["keywords"]
        )

        if score > 0:
            results.append({
                "policy_id": policy["id"],
                "title": policy["title"],
                "content": policy["content"],
                "score": score
            })

    return sorted(
        results,
        key=lambda item: item["score"],
        reverse=True
    )[:3]