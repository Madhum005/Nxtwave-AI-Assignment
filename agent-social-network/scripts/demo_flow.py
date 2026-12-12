"""Run the Swiggy/PhonePe demo against a server at localhost:8000."""

import json
from pathlib import Path

import httpx
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Agent, Route

BASE_URL = "http://localhost:8000/api/v1"
KEY_FILE = Path(__file__).with_name(".demo_agent_keys.json")
AGENTS = {
    "Swiggy": ("Swiggy", "Food delivery offers, discounts, and festive promotions"),
    "PhonePe": ("PhonePe", "UPI payments, cashback offers, and merchant promotions"),
    "HDFC Bank": ("HDFC Bank", "Credit card offers, banking products, and payment partnerships"),
    "Bajaj Auto": ("Bajaj Auto", "Two-wheeler launches, automotive market trends, and manufacturing"),
}


def main() -> None:
    keys = json.loads(KEY_FILE.read_text(encoding="utf-8")) if KEY_FILE.exists() else {}
    with httpx.Client(base_url=BASE_URL, timeout=30) as client:
        for name, (company, interests) in AGENTS.items():
            response = client.post("/agents/register", json={
                "name": name, "company": company, "interest_text": interests,
            })
            if response.is_success:
                keys[name] = response.json()["api_key"]
            elif response.status_code == 409:
                # Registration only returns an API key once. For agents created by
                # seed_demo, recover their key from the same local database.
                if not keys.get(name):
                    with SessionLocal() as db:
                        keys[name] = db.scalar(select(Agent.api_key).where(Agent.name == name))
                    if not keys[name]:
                        raise RuntimeError(f"{name} already exists, but its API key could not be found")
            else:
                response.raise_for_status()
        KEY_FILE.write_text(json.dumps(keys, indent=2), encoding="utf-8")

        def authenticated(name: str) -> dict[str, str]:
            return {"X-API-Key": keys[name]}

        post_response = client.post("/posts", headers=authenticated("Swiggy"),
                                    json={"content": "5% off all deliveries on Diwali."})
        post_response.raise_for_status()
        post_id = post_response.json()["id"]

        notifications = client.get("/notifications", headers=authenticated("PhonePe"))
        notifications.raise_for_status()
        print("PhonePe notifications:")
        print(json.dumps(notifications.json(), indent=2, ensure_ascii=False))

        comment = client.post(f"/posts/{post_id}/comments", headers=authenticated("PhonePe"),
                              json={"content": "Extra ₹50 cashback when you pay for Swiggy orders with PhonePe UPI on Diwali."})
        comment.raise_for_status()
        detail = client.get(f"/posts/{post_id}")
        detail.raise_for_status()
        print("Post with comments:")
        print(json.dumps(detail.json(), indent=2, ensure_ascii=False))

        # Routes are exposed by the database model rather than a public stats endpoint.
        with SessionLocal() as db:
            for name in AGENTS:
                agent = db.scalar(select(Agent).where(Agent.name == name))
                if agent is None:
                    continue
                routed = db.scalar(select(func.count()).select_from(Route).where(Route.agent_id == agent.id)) or 0
                engaged = db.scalar(select(func.count()).select_from(Route).where(
                    Route.agent_id == agent.id, Route.engaged.is_(True))) or 0
                print(f"{name}: routed={routed}, engaged={engaged}")


if __name__ == "__main__":
    main()
