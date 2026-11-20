"""Domain models for the order service."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class OrderStatus(str, Enum):
    DRAFT = "draft"
    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


# Statuses from which an order may still be cancelled by the customer.
CANCELLABLE_STATUSES = frozenset({OrderStatus.DRAFT, OrderStatus.PENDING_PAYMENT})

# Statuses that represent money having changed hands.
SETTLED_STATUSES = frozenset({OrderStatus.PAID, OrderStatus.FULFILLED})


@dataclass
class LineItem:
    sku: str
    quantity: int
    unit_price_cents: int
    discount_cents: int = 0

    @property
    def subtotal_cents(self) -> int:
        gross = self.quantity * self.unit_price_cents
        return gross - self.discount_cents


@dataclass
class Customer:
    customer_id: str
    email: str
    country_code: str
    is_business: bool = False
    tax_id: Optional[str] = None


@dataclass
class Order:
    order_id: str
    customer: Customer
    items: list = field(default_factory=list)
    status: OrderStatus = OrderStatus.DRAFT
    currency: str = "USD"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    paid_at: Optional[datetime] = None
    notes: str = ""

    @property
    def subtotal_cents(self) -> int:
        return sum(item.subtotal_cents for item in self.items)

    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)

    def can_cancel(self) -> bool:
        return self.status in CANCELLABLE_STATUSES

    def mark_paid(self, when: Optional[datetime] = None) -> None:
        if self.status != OrderStatus.PENDING_PAYMENT:
            raise ValueError(f"cannot mark {self.status.value} order as paid")
        self.status = OrderStatus.PAID
        self.paid_at = when or datetime.now(timezone.utc)


@dataclass
class Payment:
    payment_id: str
    order_id: str
    amount_cents: int
    currency: str
    provider: str
    captured: bool = False
    failure_reason: Optional[str] = None
