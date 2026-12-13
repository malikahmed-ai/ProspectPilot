"""Transactional credit ledger operations.

The user-row write lock serializes balance changes for a given account.
On PostgreSQL it is a row lock; on SQLite the no-op UPDATE obtains the
write reservation because SQLite ignores SELECT ... FOR UPDATE.
"""

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models import User, CreditTransaction

VALID_ADDITION_TYPES = {"purchase", "subscription", "refund", "admin_adjustment"}


def get_credit_balance(db: Session, user_id: int) -> int:
    balance = (
        db.query(func.coalesce(func.sum(CreditTransaction.credit_delta), 0))
        .filter(CreditTransaction.user_id == user_id)
        .scalar()
    )
    return int(balance)


def _lock_user_for_ledger_write(db: Session, user_id: int) -> User:
    # UPDATE is intentional: it acquires a database write lock on SQLite too.
    updated = (
        db.query(User)
        .filter(User.id == user_id)
        .update({User.id: User.id}, synchronize_session=False)
    )
    if updated != 1:
        raise ValueError("User not found.")
    return db.query(User).filter(User.id == user_id).first()


def _get_existing_reference(db: Session, reference_key: str | None):
    if not reference_key:
        return None
    return (
        db.query(CreditTransaction)
        .filter(CreditTransaction.reference_key == reference_key)
        .first()
    )


def _validate_existing(
    existing: CreditTransaction,
    *,
    user_id: int,
    amount_delta: int,
    transaction_type: str,
    related_reference_key: str | None,
) -> CreditTransaction:
    if (
        existing.user_id != user_id
        or existing.credit_delta != amount_delta
        or existing.transaction_type != transaction_type
        or existing.related_reference_key != related_reference_key
    ):
        raise ValueError("Reference key already used.")
    return existing


def add_credits(
    db: Session,
    user_id: int,
    amount: int,
    transaction_type: str,
    description: str,
    reference_key: str | None = None,
    related_reference_key: str | None = None,
):
    if amount <= 0:
        raise ValueError("Credit amount must be positive.")
    if transaction_type not in VALID_ADDITION_TYPES:
        raise ValueError("Invalid credit transaction type.")
    if transaction_type == "refund" and not related_reference_key:
        raise ValueError("Refund must reference its original usage transaction.")

    try:
        _lock_user_for_ledger_write(db, user_id)

        existing = _get_existing_reference(db, reference_key)
        if existing:
            result = _validate_existing(
                existing,
                user_id=user_id,
                amount_delta=amount,
                transaction_type=transaction_type,
                related_reference_key=related_reference_key,
            )
            db.commit()
            return result

        if transaction_type == "refund":
            original = (
                db.query(CreditTransaction)
                .filter(
                    CreditTransaction.user_id == user_id,
                    CreditTransaction.reference_key == related_reference_key,
                    CreditTransaction.transaction_type == "usage",
                    CreditTransaction.credit_delta == -amount,
                )
                .first()
            )
            if original is None:
                raise ValueError("Original usage transaction not found for refund.")

            prior_refund = (
                db.query(CreditTransaction)
                .filter(
                    CreditTransaction.user_id == user_id,
                    CreditTransaction.transaction_type == "refund",
                    CreditTransaction.related_reference_key == related_reference_key,
                )
                .first()
            )
            if prior_refund:
                raise ValueError("This usage transaction has already been refunded.")

        balance = get_credit_balance(db, user_id)
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=transaction_type,
            credit_delta=amount,
            balance_after=balance + amount,
            reference_key=reference_key,
            related_reference_key=related_reference_key,
            description=description,
        )
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return transaction

    except IntegrityError:
        db.rollback()
        existing = _get_existing_reference(db, reference_key)
        if existing:
            return _validate_existing(
                existing,
                user_id=user_id,
                amount_delta=amount,
                transaction_type=transaction_type,
                related_reference_key=related_reference_key,
            )
        raise
    except Exception:
        db.rollback()
        raise


def consume_credits(
    db: Session,
    user_id: int,
    amount: int,
    description: str,
    reference_key: str | None = None,
):
    if amount <= 0:
        raise ValueError("Credit amount must be positive.")

    try:
        _lock_user_for_ledger_write(db, user_id)

        existing = _get_existing_reference(db, reference_key)
        if existing:
            result = _validate_existing(
                existing,
                user_id=user_id,
                amount_delta=-amount,
                transaction_type="usage",
                related_reference_key=None,
            )
            db.commit()
            return result

        balance = get_credit_balance(db, user_id)
        if balance < amount:
            raise ValueError("Insufficient credits.")

        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type="usage",
            credit_delta=-amount,
            balance_after=balance - amount,
            reference_key=reference_key,
            description=description,
        )
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return transaction

    except IntegrityError:
        db.rollback()
        existing = _get_existing_reference(db, reference_key)
        if existing:
            return _validate_existing(
                existing,
                user_id=user_id,
                amount_delta=-amount,
                transaction_type="usage",
                related_reference_key=None,
            )
        raise
    except Exception:
        db.rollback()
        raise
