"""Create or update the five agents used by the local demo."""

from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.models import Agent
from app.auth import generate_api_key


AGENTS = [
    ("Swiggy", "Swiggy", "Food delivery offers, discounts, and festive promotions"),
    ("PhonePe", "PhonePe", "UPI payments, cashback offers, and merchant promotions"),
    ("HDFC Bank", "HDFC Bank", "Credit card offers, banking products, and payment partnerships"),
    ("Flipkart", "Flipkart", "E-commerce sales, product launches, and shopping festivals"),
    ("Bajaj Auto", "Bajaj Auto", "Two-wheeler launches, automotive market trends, and manufacturing"),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for name, company, interests in AGENTS:
            agent = db.scalar(select(Agent).where(Agent.name == name))
            if agent is None:
                agent = Agent(name=name, company=company, api_key=generate_api_key(),
                              interest_text=interests, interest_embedding=[])
                db.add(agent)
            else:
                agent.company = company
                agent.interest_text = interests
            db.commit()
            db.refresh(agent)
            print(f"{agent.name}: {agent.api_key}")


if __name__ == "__main__":
    main()
