from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import CreditTransaction, Payment, Subscription, User
from app.schemas.billing import (
    CheckoutRequest,
    CreditBalanceResponse,
    CreditTransactionResponse,
    PaymentResponse,
    PlanResponse,
    SubscriptionResponse,
)
from app.services.billing import get_active_plans
from app.services.credits import get_credit_balance
from app.services.payments import create_pending_payment
from app.services.rate_limit import limiter
from app.services.security import get_current_user

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/plans", response_model=list[PlanResponse])
@limiter.limit("60/minute")
def list_plans(request: Request, db: Session = Depends(get_db)):
    return get_active_plans(db)


@router.get("/credits", response_model=CreditBalanceResponse)
@limiter.limit("30/minute")
def credit_balance(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"balance": get_credit_balance(db, current_user.id)}


@router.post("/checkout")
@limiter.limit("5/minute")
def create_checkout(
    request: Request,
    checkout_data: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        payment = create_pending_payment(
            db=db,
            user_id=current_user.id,
            plan_slug=checkout_data.plan_slug,
            # Test placeholder only. It does not charge a customer.
            provider="test",
        )
        return {
            "success": True,
            "message": "Pending payment created. No charge was made.",
            "payment_id": payment.id,
            "status": payment.status,
            "amount_minor": payment.amount_minor,
            "currency": payment.currency,
        }
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="The selected plan is not available for checkout.",
        )


@router.get("/payments", response_model=list[PaymentResponse])
@limiter.limit("30/minute")
def payment_history(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Payment)
        .filter(Payment.user_id == current_user.id)
        .order_by(Payment.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.get(
    "/credits/transactions",
    response_model=list[CreditTransactionResponse],
)
@limiter.limit("30/minute")
def credit_transaction_history(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(CreditTransaction)
        .filter(CreditTransaction.user_id == current_user.id)
        .order_by(CreditTransaction.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.get("/subscription", response_model=SubscriptionResponse | None)
@limiter.limit("20/minute")
def get_current_subscription(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Subscription)
        .filter(
            Subscription.user_id == current_user.id,
            Subscription.status.in_(["active", "pending", "past_due"]),
        )
        .order_by(Subscription.created_at.desc())
        .first()
    )


@router.post("/subscription/cancel")
@limiter.limit("5/minute")
def cancel_subscription(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    subscription = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == current_user.id,
            Subscription.status == "active",
            Subscription.cancel_at_period_end.is_(False),
        )
        .order_by(Subscription.created_at.desc())
        .first()
    )

    if subscription is None:
        raise HTTPException(
            status_code=404,
            detail="No active subscription available to cancel.",
        )

    # This only records the local cancellation flag. A real provider-side
    # cancellation must be implemented when a payment gateway is connected.
    subscription.cancel_at_period_end = True
    db.commit()
    db.refresh(subscription)

    return {
        "success": True,
        "message": "Local cancellation flag recorded.",
        "provider_cancellation_connected": False,
        "subscription_id": subscription.id,
        "cancel_at_period_end": subscription.cancel_at_period_end,
    }
