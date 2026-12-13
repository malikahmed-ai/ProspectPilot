
import calendar
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.database.models import (
    Payment,
    Plan,
    User,
    Subscription,
    CreditTransaction,
)
from app.services.credits import get_credit_balance


def utc_now():
    return datetime.now(timezone.utc)


def add_one_month(value: datetime) -> datetime:
    """Add one calendar month without overflowing the target month."""
    next_month = value.month % 12 + 1
    next_year = value.year + (1 if value.month == 12 else 0)

    last_day = calendar.monthrange(next_year, next_month)[1]
    day = min(value.day, last_day)

    return value.replace(
        year=next_year,
        month=next_month,
        day=day,
    )


def create_pending_payment(
    db: Session,
    user_id: int,
    plan_slug: str,
    provider: str,
):
    if not provider or len(provider) > 50:
        raise ValueError("Invalid payment provider.")

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise ValueError("User not found.")

    plan = db.query(Plan).filter(
        Plan.slug == plan_slug,
        Plan.is_active.is_(True),
    ).first()

    if plan is None:
        raise ValueError("Plan not found or inactive.")

    if plan.price_minor <= 0:
        raise ValueError(
            "This plan has no configured purchase price."
        )

    payment = Payment(
        user_id=user.id,
        plan_id=plan.id,
        provider=provider,
        amount_minor=plan.price_minor,
        currency=plan.currency,
        status="pending",
    )

    try:
        db.add(payment)
        db.commit()
        db.refresh(payment)
        return payment

    except Exception:
        db.rollback()
        raise


def mark_payment_failed(
    db: Session,
    payment_id: int,
    reason: str,
):
    try:
        payment = (
            db.query(Payment)
            .filter(Payment.id == payment_id)
            .with_for_update()
            .first()
        )

        if payment is None:
            raise ValueError("Payment not found.")

        if payment.status == "verified":
            raise ValueError(
                "A verified payment cannot be marked failed."
            )

        payment.status = "failed"
        payment.failure_reason = reason[:2000]

        db.commit()
        db.refresh(payment)

        return payment

    except Exception:
        db.rollback()
        raise


def verify_and_credit_payment(
    db: Session,
    payment_id: int,
    provider: str,
    provider_event_id: str,
    paid_amount_minor: int,
    paid_currency: str,
):
    if not provider_event_id:
        raise ValueError("Provider event ID is required.")

    try:
        payment = (
            db.query(Payment)
            .filter(Payment.id == payment_id)
            .with_for_update()
            .first()
        )

        if payment is None:
            raise ValueError("Payment not found.")

        # Idempotency: do not grant credits twice.
        if payment.status == "verified":
            if payment.provider_event_id != provider_event_id:
                raise ValueError(
                    "Payment was verified with a different event."
                )

            existing = (
                db.query(CreditTransaction)
                .filter(
                    CreditTransaction.reference_key
                    == f"payment-{payment.id}"
                )
                .first()
            )

            if existing is None:
                raise ValueError(
                    "Verified payment has no credit transaction."
                )

            return existing

        if payment.status != "pending":
            raise ValueError("Payment is not pending.")

        if payment.provider != provider:
            raise ValueError("Payment provider mismatch.")

        if payment.amount_minor != paid_amount_minor:
            raise ValueError("Payment amount mismatch.")

        if payment.currency.upper() != paid_currency.upper():
            raise ValueError("Payment currency mismatch.")

        duplicate_event = (
            db.query(Payment)
            .filter(
                Payment.provider_event_id == provider_event_id,
                Payment.id != payment.id,
            )
            .first()
        )

        if duplicate_event:
            raise ValueError("Provider event already processed.")

        # Acquire the same per-user write lock used by credit operations.
        # The no-op UPDATE also serializes writers on SQLite, where
        # SELECT ... FOR UPDATE is ignored.
        locked_user_count = (
            db.query(User)
            .filter(User.id == payment.user_id)
            .update({User.id: User.id}, synchronize_session=False)
        )
        if locked_user_count != 1:
            raise ValueError("Payment user not found.")

        user = db.query(User).filter(User.id == payment.user_id).first()
        if user is None:
            raise ValueError("Payment user not found.")

        # Another webhook may have completed while this transaction waited
        # for the per-user write lock. Refresh the payment before crediting.
        db.refresh(payment)
        if payment.status == "verified":
            if payment.provider_event_id != provider_event_id:
                raise ValueError("Payment was verified with a different event.")
            already_credited = (
                db.query(CreditTransaction)
                .filter(CreditTransaction.reference_key == f"payment-{payment.id}")
                .first()
            )
            if already_credited is None:
                raise ValueError("Verified payment has no credit transaction.")
            db.commit()
            return already_credited
        if payment.status != "pending":
            raise ValueError("Payment is not pending.")

        plan = (
            db.query(Plan)
            .filter(Plan.id == payment.plan_id)
            .first()
        )

        if plan is None or plan.credits <= 0:
            raise ValueError("Invalid plan credit configuration.")

        reference_key = f"payment-{payment.id}"

        existing_transaction = (
            db.query(CreditTransaction)
            .filter(
                CreditTransaction.reference_key == reference_key
            )
            .first()
        )

        if existing_transaction:
            raise ValueError(
                "Payment credit transaction already exists."
            )

        balance = get_credit_balance(db, user.id)
        new_balance = balance + plan.credits

        if plan.billing_interval == "one_time":
            transaction_type = "purchase"

        elif plan.billing_interval == "month":
            transaction_type = "subscription"

        else:
            raise ValueError(
                "Unsupported billing interval."
            )

        credit_transaction = CreditTransaction(
            user_id=user.id,
            payment_id=payment.id,
            transaction_type=transaction_type,
            credit_delta=plan.credits,
            balance_after=new_balance,
            reference_key=reference_key,
            description=f"Credits from payment #{payment.id}",
        )

        # Activate or renew subscription only for monthly plans.
        if plan.billing_interval == "month":

            subscription = None

            if payment.subscription_id is not None:
                subscription = (
                    db.query(Subscription)
                    .filter(
                        Subscription.id == payment.subscription_id,
                        Subscription.user_id == user.id,
                    )
                    .with_for_update()
                    .first()
                )

                if subscription is None:
                    raise ValueError(
                        "Linked subscription not found."
                    )

                if subscription.plan_id != plan.id:
                    raise ValueError(
                        "Subscription plan mismatch."
                    )

            now = utc_now()

            if subscription is None:
                period_start = now
                period_end = add_one_month(period_start)

                subscription = Subscription(
                    user_id=user.id,
                    plan_id=plan.id,
                    status="active",
                    current_period_start=period_start,
                    current_period_end=period_end,
                    cancel_at_period_end=False,
                    provider=provider,
                )

                db.add(subscription)

            else:
                if subscription.status not in {
                    "active",
                    "past_due",
                }:
                    raise ValueError(
                        "Subscription cannot be renewed in its current state."
                    )

                period_start = subscription.current_period_end

                if period_start is None or period_start < now:
                    period_start = now

                subscription.current_period_start = period_start
                subscription.current_period_end = add_one_month(
                    period_start
                )
                subscription.status = "active"
                subscription.cancel_at_period_end = False

            db.flush()
            payment.subscription_id = subscription.id

        payment.status = "verified"
        payment.provider_event_id = provider_event_id
        payment.verified_at = utc_now()

        db.add(credit_transaction)

        # Payment, subscription and credits commit together.
        db.commit()
        db.refresh(credit_transaction)

        return credit_transaction

    except Exception:
        db.rollback()
        raise
