import pytest
from app.database.models import (
    User,
    Plan,
    Payment,
    CreditTransaction,
    Subscription,
)
from app.services.payments import (
    create_pending_payment,
    mark_payment_failed,
    verify_and_credit_payment,
)
from app.services.credits import get_credit_balance

@pytest.fixture
def payment_user(db_session):
    user = User(
        email="payment-test@example.com",
        password_hash="test-password-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def paid_plan(db_session):
    plan = Plan(
        name="Test Professional",
        slug="test-professional",
        description="Test plan",
        price_minor=1500,
        currency="USD",
        credits=100,
        billing_interval="month",
        is_active=True,
    )

    db_session.add(plan)
    db_session.commit()
    db_session.refresh(plan)

    return plan


def test_create_pending_payment(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    assert payment.status == "pending"
    assert payment.amount_minor == 1500
    assert payment.currency == "USD"
    assert payment.user_id == payment_user.id


def test_zero_price_plan_rejected(
    db_session,
    payment_user,
):
    free_plan = Plan(
        name="Free Test",
        slug="free-test",
        price_minor=0,
        currency="USD",
        credits=20,
        billing_interval="month",
        is_active=True,
    )

    db_session.add(free_plan)
    db_session.commit()

    with pytest.raises(
        ValueError,
        match="no configured purchase price",
    ):
        create_pending_payment(
            db=db_session,
            user_id=payment_user.id,
            plan_slug=free_plan.slug,
            provider="test",
        )


def test_mark_payment_failed(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    failed = mark_payment_failed(
        db=db_session,
        payment_id=payment.id,
        reason="Test payment failure",
    )

    assert failed.status == "failed"
    assert failed.failure_reason == "Test payment failure"


def test_missing_payment_rejected(db_session):
    with pytest.raises(
        ValueError,
        match="Payment not found",
    ):
        mark_payment_failed(
            db=db_session,
            payment_id=999999,
            reason="Test",
        )



def test_verify_payment_adds_credits(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    transaction = verify_and_credit_payment(
        db=db_session,
        payment_id=payment.id,
        provider="test",
        provider_event_id="event-001",
        paid_amount_minor=1500,
        paid_currency="USD",
    )

    db_session.refresh(payment)

    assert payment.status == "verified"
    assert payment.provider_event_id == "event-001"
    assert transaction.credit_delta == 100
    assert transaction.payment_id == payment.id
    assert get_credit_balance(db_session, payment_user.id) == 100


def test_duplicate_verification_does_not_add_credits(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    first = verify_and_credit_payment(
        db_session,
        payment.id,
        "test",
        "event-002",
        1500,
        "USD",
    )

    second = verify_and_credit_payment(
        db_session,
        payment.id,
        "test",
        "event-002",
        1500,
        "USD",
    )

    assert first.id == second.id
    assert get_credit_balance(db_session, payment_user.id) == 100


def test_wrong_amount_does_not_verify_payment(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    with pytest.raises(ValueError, match="amount mismatch"):
        verify_and_credit_payment(
            db_session,
            payment.id,
            "test",
            "event-003",
            1000,
            "USD",
        )

    db_session.refresh(payment)

    assert payment.status == "pending"
    assert get_credit_balance(db_session, payment_user.id) == 0


def test_wrong_currency_does_not_verify_payment(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    with pytest.raises(ValueError, match="currency mismatch"):
        verify_and_credit_payment(
            db_session,
            payment.id,
            "test",
            "event-004",
            1500,
            "EUR",
        )

    db_session.refresh(payment)

    assert payment.status == "pending"
    assert get_credit_balance(db_session, payment_user.id) == 0



def test_same_provider_event_cannot_verify_another_payment(
    db_session,
    payment_user,
    paid_plan,
):
    first_payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    second_payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    verify_and_credit_payment(
        db_session,
        first_payment.id,
        "test",
        "event-shared",
        1500,
        "USD",
    )

    with pytest.raises(ValueError, match="Provider event already processed"):
        verify_and_credit_payment(
            db_session,
            second_payment.id,
            "test",
            "event-shared",
            1500,
            "USD",
        )

    db_session.refresh(second_payment)

    assert second_payment.status == "pending"
    assert get_credit_balance(db_session, payment_user.id) == 100



def test_wrong_provider_does_not_verify_payment(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    with pytest.raises(ValueError, match="provider mismatch"):
        verify_and_credit_payment(
            db_session,
            payment.id,
            "another-provider",
            "event-005",
            1500,
            "USD",
        )

    db_session.refresh(payment)

    assert payment.status == "pending"
    assert get_credit_balance(db_session, payment_user.id) == 0



def test_failed_payment_cannot_be_verified(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    mark_payment_failed(
        db=db_session,
        payment_id=payment.id,
        reason="Payment declined",
    )

    with pytest.raises(ValueError, match="not pending"):
        verify_and_credit_payment(
            db_session,
            payment.id,
            "test",
            "event-006",
            1500,
            "USD",
        )

    db_session.refresh(payment)

    assert payment.status == "failed"
    assert get_credit_balance(db_session, payment_user.id) == 0



def test_monthly_payment_activates_subscription(
    db_session,
    payment_user,
    paid_plan,
):
    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=paid_plan.slug,
        provider="test",
    )

    verify_and_credit_payment(
        db=db_session,
        payment_id=payment.id,
        provider="test",
        provider_event_id="subscription-event-001",
        paid_amount_minor=1500,
        paid_currency="USD",
    )

    db_session.refresh(payment)

    subscription = (
        db_session.query(Subscription)
        .filter(
            Subscription.user_id == payment_user.id
        )
        .first()
    )

    assert subscription is not None
    assert subscription.status == "active"
    assert subscription.plan_id == paid_plan.id
    assert subscription.current_period_start is not None
    assert subscription.current_period_end is not None
    assert subscription.current_period_end > subscription.current_period_start
    assert payment.subscription_id == subscription.id
    assert get_credit_balance(db_session, payment_user.id) == 100


def test_one_time_payment_does_not_create_subscription(
    db_session,
    payment_user,
):
    one_time_plan = Plan(
        name="One Time Pack",
        slug="one-time-test",
        description="One-time credit pack",
        price_minor=500,
        currency="USD",
        credits=10,
        billing_interval="one_time",
        is_active=True,
    )

    db_session.add(one_time_plan)
    db_session.commit()
    db_session.refresh(one_time_plan)

    payment = create_pending_payment(
        db=db_session,
        user_id=payment_user.id,
        plan_slug=one_time_plan.slug,
        provider="test",
    )

    verify_and_credit_payment(
        db=db_session,
        payment_id=payment.id,
        provider="test",
        provider_event_id="one-time-event-001",
        paid_amount_minor=500,
        paid_currency="USD",
    )

    subscription_count = (
        db_session.query(Subscription)
        .filter(
            Subscription.user_id == payment_user.id
        )
        .count()
    )

    assert subscription_count == 0
    assert get_credit_balance(db_session, payment_user.id) == 10
