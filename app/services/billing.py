
from sqlalchemy.orm import Session

from app.database.models import Plan


DEFAULT_PLANS = [
    {
        "name": "Starter",
        "slug": "starter",
        "description": "For individuals getting started.",
        "price_minor": 0,
        "currency": "USD",
        "credits": 20,
        "billing_interval": "month",
    },
    {
        "name": "Professional",
        "slug": "professional",
        "description": "For growing sales research needs.",
        "price_minor": 0,
        "currency": "USD",
        "credits": 100,
        "billing_interval": "month",
    },
    {
        "name": "Business",
        "slug": "business",
        "description": "For teams with higher research needs.",
        "price_minor": 0,
        "currency": "USD",
        "credits": 300,
        "billing_interval": "month",
    },
    {
        "name": "Small Credit Pack",
        "slug": "credits-10",
        "description": "One-time purchase of 10 credits.",
        "price_minor": 0,
        "currency": "USD",
        "credits": 10,
        "billing_interval": "one_time",
    },
    {
        "name": "Medium Credit Pack",
        "slug": "credits-50",
        "description": "One-time purchase of 50 credits.",
        "price_minor": 0,
        "currency": "USD",
        "credits": 50,
        "billing_interval": "one_time",
    },
    {
        "name": "Large Credit Pack",
        "slug": "credits-100",
        "description": "One-time purchase of 100 credits.",
        "price_minor": 0,
        "currency": "USD",
        "credits": 100,
        "billing_interval": "one_time",
    },
]


def seed_default_plans(db: Session):
    created = 0

    for plan_data in DEFAULT_PLANS:
        existing = (
            db.query(Plan)
            .filter(Plan.slug == plan_data["slug"])
            .first()
        )

        if existing:
            continue

        db.add(Plan(**plan_data))
        created += 1

    db.commit()

    return {
        "success": True,
        "created": created,
        "total": db.query(Plan).count(),
    }


def get_active_plans(db: Session):
    return (
        db.query(Plan)
        .filter(Plan.is_active.is_(True))
        .order_by(Plan.id.asc())
        .all()
    )
