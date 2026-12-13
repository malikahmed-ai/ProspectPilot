
import pytest

from app.database.models import User
from app.services.credits import (
    add_credits,
    consume_credits,
    get_credit_balance,
)


@pytest.fixture
def test_user(db_session):
    user = User(
        email="credits-test@example.com",
        password_hash="test-password-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def test_add_credits(db_session, test_user):
    add_credits(
        db=db_session,
        user_id=test_user.id,
        amount=10,
        transaction_type="purchase",
        description="Test credit purchase",
    )

    assert get_credit_balance(db_session, test_user.id) == 10


def test_consume_credits(db_session, test_user):
    add_credits(
        db=db_session,
        user_id=test_user.id,
        amount=10,
        transaction_type="purchase",
        description="Test credit purchase",
    )

    consume_credits(
        db=db_session,
        user_id=test_user.id,
        amount=3,
        description="Test research",
    )

    assert get_credit_balance(db_session, test_user.id) == 7


def test_insufficient_credits(db_session, test_user):
    with pytest.raises(ValueError, match="Insufficient credits"):
        consume_credits(
            db=db_session,
            user_id=test_user.id,
            amount=1,
            description="Test research",
        )

    assert get_credit_balance(db_session, test_user.id) == 0


def test_refund_credits(db_session, test_user):
    add_credits(
        db=db_session,
        user_id=test_user.id,
        amount=5,
        transaction_type="purchase",
        description="Test credit purchase",
    )

    consume_credits(
        db=db_session,
        user_id=test_user.id,
        amount=1,
        description="Test research",
        reference_key="research-test-001",
    )

    add_credits(
        db=db_session,
        user_id=test_user.id,
        amount=1,
        transaction_type="refund",
        description="Failed research refund",
        reference_key="research-test-001-refund",
        related_reference_key="research-test-001",
    )

    assert get_credit_balance(db_session, test_user.id) == 5


def test_duplicate_credit_reference(db_session, test_user):
    add_credits(
        db=db_session,
        user_id=test_user.id,
        amount=10,
        transaction_type="purchase",
        description="Test purchase",
        reference_key="payment-test-001",
    )

    # Same payment reference dobara process karne par
    # credits dobara add nahi hone chahiye.
    add_credits(
        db=db_session,
        user_id=test_user.id,
        amount=10,
        transaction_type="purchase",
        description="Test purchase",
        reference_key="payment-test-001",
    )

    assert get_credit_balance(db_session, test_user.id) == 10

def test_refund_requires_original_usage(db_session, test_user):
    with pytest.raises(ValueError, match="Original usage transaction not found"):
        add_credits(
            db=db_session,
            user_id=test_user.id,
            amount=1,
            transaction_type="refund",
            description="Invalid refund",
            reference_key="refund-without-usage",
            related_reference_key="missing-usage",
        )


def test_usage_can_only_be_refunded_once(db_session, test_user):
    add_credits(
        db=db_session,
        user_id=test_user.id,
        amount=5,
        transaction_type="purchase",
        description="Seed credits",
        reference_key="refund-once-seed",
    )
    consume_credits(
        db=db_session,
        user_id=test_user.id,
        amount=2,
        description="Research",
        reference_key="refund-once-usage",
    )
    add_credits(
        db=db_session,
        user_id=test_user.id,
        amount=2,
        transaction_type="refund",
        description="First refund",
        reference_key="refund-once-first",
        related_reference_key="refund-once-usage",
    )

    with pytest.raises(ValueError, match="already been refunded"):
        add_credits(
            db=db_session,
            user_id=test_user.id,
            amount=2,
            transaction_type="refund",
            description="Second refund",
            reference_key="refund-once-second",
            related_reference_key="refund-once-usage",
        )

    assert get_credit_balance(db_session, test_user.id) == 5
