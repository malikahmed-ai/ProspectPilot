
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PlanResponse(BaseModel):
    id: int
    name: str
    slug: str
    description: str | None
    price_minor: int
    currency: str
    credits: int
    billing_interval: str

    model_config = ConfigDict(from_attributes=True)


class CreditBalanceResponse(BaseModel):
    balance: int


class CreditTransactionResponse(BaseModel):
    id: int
    transaction_type: str
    credit_delta: int
    balance_after: int
    description: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CheckoutRequest(BaseModel):
    plan_slug: str = Field(min_length=1, max_length=50)


class PaymentResponse(BaseModel):
    id: int
    plan_id: int
    subscription_id: int | None
    provider: str
    provider_payment_id: str | None
    amount_minor: int
    currency: str
    status: str
    created_at: datetime
    verified_at: datetime | None
    failure_reason: str | None

    model_config = ConfigDict(from_attributes=True)



class SubscriptionResponse(BaseModel):
    id: int
    plan_id: int
    status: str
    current_period_start: datetime | None
    current_period_end: datetime | None
    cancel_at_period_end: bool
    provider: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
